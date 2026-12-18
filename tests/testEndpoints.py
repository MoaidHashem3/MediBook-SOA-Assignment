"""Sequential MediBook-26 checks. Database writes require explicit --write."""
import argparse
from collections import Counter
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json
import os
from pathlib import Path
import secrets
from uuid import uuid4

import requests


COLLECTION = Path(__file__).resolve().parents[1] / "postman" / "medibook-26.postman_collection.json"
SERVICES = ("appointment", "doctor", "billing", "patient", "notification")
MISSING_ID = 2147483647  # Expected to be absent in the seeded database.
EXPECTED_PLANS = {"BASIC": (50, 200), "GOLD": (80, 500), "STAFF": (100, 300)}
BOOKING_FEE = Decimal("46.00")
LOYALTY_THRESHOLD = 5
LOYALTY_RATE = Decimal("0.10")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def equal(actual, expected, field):
    require(actual == expected, f"{field}: expected {expected!r}, got {actual!r}")


def fields(**expected):
    def check(data):
        for key, value in expected.items():
            equal(data.get(key), value, key)
    return check


def money(data, key, expected):
    value = data.get(key)
    require(type(value) in (int, float), f"{key}: expected a JSON number")
    equal(Decimal(str(value)), Decimal(str(expected)), key)


def walk_items(items):
    for item in items:
        if "item" in item:
            yield from walk_items(item["item"])
        elif "request" in item:
            yield item["request"]


class CaseStopped(Exception):
    """The failing check already reported its expected and actual result."""


class Checks:
    def __init__(self, urls, allow_writes):
        self.urls = urls
        self.allow_writes = allow_writes
        self.counts = Counter()
        self.session = requests.Session()

    def report(self, result, name, detail=""):
        self.counts[result] += 1
        print(f"{result:7} {name}" + (f": {detail}" if detail else ""), flush=True)

    def request(self, name, service, method, path, status=200, *, body=None,
                params=None, code=None, check=None):
        read_only = method == "GET" or (method, path) == ("POST", "/api/billing/quote")
        if not self.allow_writes and not read_only:
            raise RuntimeError(f"Write not authorized: {method} {path}")
        try:
            response = self.session.request(method, self.urls[service] + path, json=body,
                                            params=params, timeout=15, allow_redirects=False)
        except requests.RequestException as exc:
            self.report("BLOCKED", name, f"expected HTTP {status}; no HTTP response ({type(exc).__name__})")
            raise CaseStopped from exc

        try:
            equal(response.status_code, status, "HTTP status")
            require("application/json" in response.headers.get("Content-Type", "").lower(),
                    "expected application/json")
            data = response.json()
            if status >= 400:
                error = data.get("error")
                require(isinstance(error, dict), "expected an error object")
                for key in ("code", "message"):
                    require(isinstance(error.get(key), str) and error[key].strip(),
                            f"expected a non-empty error.{key}")
                if code is not None:
                    equal(error["code"], code, "error.code")
            if check is not None:
                check(data)
        except (AssertionError, ValueError, TypeError, AttributeError, KeyError) as exc:
            self.report("FAIL", name, str(exc))
            raise CaseStopped from exc

        self.report("PASS", name)
        return data


def available_slots(doctor_id, day=None):
    def check(slots):
        require(isinstance(slots, list), "expected a slot list")
        keys = [(slot["slot_date"], slot["start_time"]) for slot in slots]
        equal(keys, sorted(keys), "chronological ordering")
        for slot in slots:
            fields(doctor_id=doctor_id, status="AVAILABLE")(slot)
            equal(date.fromisoformat(slot["slot_date"]).isoformat(), slot["slot_date"], "slot date")
            require(len(slot["start_time"]) == 5 and slot["start_time"][2] == ":",
                    "start time must be HH:MM")
            if day is not None:
                equal(slot["slot_date"], day, "slot date filter")
    return check


def baseline(checks):
    call = checks.request
    doctors = None
    safe_cases = [
        (f"{service} health", service, "GET", "/health", 200,
         {"check": fields(service=service, status="UP")}) for service in SERVICES
    ]
    safe_cases.extend([
        ("Doctor listing", "doctor", "GET", "/api/doctors", 200, {
            "check": lambda rows: require(isinstance(rows, list) and bool(rows),
                                          "expected a non-empty doctor list")}),
        ("ENT filter", "doctor", "GET", "/api/doctors", 200, {
            "params": {"specialty": "ENT"},
            "check": lambda rows: require(bool(rows) and all(row["specialty"] == "ENT" for row in rows),
                                           "expected non-empty ENT-only results with the sample data")}),
        ("Doctor missing", "doctor", "GET", f"/api/doctors/{MISSING_ID}", 404, {"code": "NOT_FOUND"}),
        ("Slot missing", "doctor", "GET", f"/api/slots/{MISSING_ID}", 404, {"code": "NOT_FOUND"}),
        ("Unknown Doctor route", "doctor", "GET", "/api/missing-route", 404, {"code": "NOT_FOUND"}),
        ("Patient missing", "patient", "GET", f"/api/patients/{MISSING_ID}", 404, {"code": "NOT_FOUND"}),
        ("Unknown plan", "billing", "GET", "/api/billing/plans/UNKNOWN", 404, {"code": "NOT_FOUND"}),
        ("Invalid quote", "billing", "POST", "/api/billing/quote", 400,
         {"body": {}, "code": "VALIDATION_ERROR"}),
        ("Invoice missing", "billing", "GET", f"/api/billing/invoices/{MISSING_ID}", 404, {"code": "NOT_FOUND"}),
        ("Appointment missing", "appointment", "GET", f"/api/appointments/{MISSING_ID}", 404, {"code": "NOT_FOUND"}),
        ("Appointment filter required", "appointment", "GET", "/api/appointments", 400, {"code": "VALIDATION_ERROR"}),
        ("Notification patient filter required", "notification", "GET", "/api/notifications", 400, {"code": "VALIDATION_ERROR"}),
    ])
    for code, (coverage, cap) in EXPECTED_PLANS.items():
        def check_plan(data, plan=code, percent=coverage, maximum=cap):
            fields(plan_code=plan)(data)
            money(data, "coverage_percent", percent)
            money(data, "max_coverage", maximum)
        safe_cases.append((f"{code} plan", "billing", "GET", f"/api/billing/plans/{code}", 200,
                           {"check": check_plan}))

    for name, service, method, path, status, options in safe_cases:
        try:
            data = call(name, service, method, path, status, **options)
            if name == "Doctor listing":
                doctors = data
        except CaseStopped:
            continue

    if not doctors:
        checks.report("BLOCKED", "Doctor detail and filtered slots", "doctor listing unavailable")
        return None
    doctor = next((row for row in doctors if row.get("consultation_fee") == 600), None)
    if doctor is None:
        checks.report("BLOCKED", "Team 26 fixture", "load the sample 600 EGP doctor")
        return None

    doctor_id = doctor["doctor_id"]
    path = f"/api/doctors/{doctor_id}/slots"
    try:
        call("Doctor detail", "doctor", "GET", f"/api/doctors/{doctor_id}", check=fields(doctor_id=doctor_id))
        slots = call("Available slots sorted", "doctor", "GET", path, check=available_slots(doctor_id))
        call("Doctor rejects non-canonical date", "doctor", "GET", path, 400,
             params={"date": "2026-1-2"}, code="VALIDATION_ERROR")
        call("Appointment rejects non-canonical date", "appointment", "GET", "/api/appointments", 400,
             params={"doctor_id": doctor_id, "date": "2026-1-2"}, code="VALIDATION_ERROR")
        day = slots[0]["slot_date"] if slots else "2026-12-27"
        call("Available slots by date", "doctor", "GET", path, params={"date": day},
             check=available_slots(doctor_id, day))
    except CaseStopped:
        checks.report("BLOCKED", "Remaining doctor checks", "a preceding doctor/appointment check did not pass")
        return None
    return doctor_id, doctors


def expected_quote(consultation_fee, plan, visits):
    cents = Decimal("0.01")
    fee = consultation_fee.quantize(cents, rounding=ROUND_HALF_UP)
    discount = Decimal("0.00")
    if visits >= LOYALTY_THRESHOLD:
        discount = (fee * LOYALTY_RATE).quantize(cents, rounding=ROUND_HALF_UP)
    discounted_fee = fee - discount
    covered = Decimal("0.00")
    if plan is not None:
        percentage, cap = EXPECTED_PLANS[plan]
        coverage = (discounted_fee * Decimal(percentage) / 100).quantize(cents, rounding=ROUND_HALF_UP)
        covered = min(coverage, Decimal(cap))
    return {
        "consultation_fee": fee,
        "loyalty_discount": discount,
        "insurance_covered": covered,
        "booking_fee": BOOKING_FEE,
        "total": discounted_fee - covered + BOOKING_FEE,
    }


def quote_for(checks, patient_id, doctor_id, plan, visits, expected):
    def check(data):
        fields(patient_id=patient_id, doctor_id=doctor_id, insurance_plan=plan)(data)
        for key, amount in expected.items():
            money(data, key, amount)

    label = f"{plan or 'No insurance'} quote, doctor #{doctor_id}, {visits} visits"
    data = checks.request(label, "billing", "POST", "/api/billing/quote",
                          body={"patient_id": patient_id, "doctor_id": doctor_id}, check=check)
    print("  EGP (expected/actual): " + ", ".join(
        f"{key}={amount:.2f}/{data[key]:.2f}" for key, amount in expected.items()), flush=True)


def reference_quote(checks, patient_id, doctor_id, plan, visits, total, discount, covered):
    quote_for(checks, patient_id, doctor_id, plan, visits, {
        "consultation_fee": Decimal("600.00"), "loyalty_discount": Decimal(discount),
        "insurance_covered": Decimal(covered), "booking_fee": BOOKING_FEE, "total": Decimal(total),
    })

def check_history(data, appointment_id, *, patient_id=None, day=None):
    matches = [row for row in data["appointments"] if row["appointment_id"] == appointment_id]
    equal(len(matches), 1, "matching appointment")
    if patient_id is not None:
        equal(matches[0]["patient_id"], patient_id, "history patient")
    if day is not None:
        equal(matches[0]["slot_date"], day, "dashboard date")
        equal(matches[0]["patient_name"], "MediBook Integration GOLD", "dashboard patient name")


def workflow(checks, reference_doctor_id, doctors, day, fault):
    call = checks.request
    for candidate in doctors:
        doctor_id = candidate["doctor_id"]
        slots = call(f"Available slots for doctor #{doctor_id}", "doctor", "GET",
                     f"/api/doctors/{doctor_id}/slots", params={"date": day},
                     check=available_slots(doctor_id, day))
        if slots:
            break
    else:
        checks.report("BLOCKED", "Write workflow", f"no available sample slot on {day}; no records written")
        return

    def check_doctor(data):
        fields(doctor_id=doctor_id)(data)
        fee = data.get("consultation_fee")
        require(type(fee) in (int, float), "expected numeric consultation fee")
        amount = Decimal(str(fee))
        require(amount.is_finite() and amount >= 0, "expected a finite, non-negative consultation fee")

    selected = call("Selected doctor consultation fee", "doctor", "GET",
                    f"/api/doctors/{doctor_id}", check=check_doctor)
    consultation_fee = Decimal(str(selected["consultation_fee"]))
    other_doctor_id = next((row["doctor_id"] for row in doctors if row["doctor_id"] != doctor_id), None)
    slot_id = slots[0]["slot_id"]
    slot_path = f"/api/slots/{slot_id}"
    token = uuid4().hex[:12]
    password = secrets.token_urlsafe(16)
    base_account = {"phone": "01000000000", "password": password}
    patient = {}
    gold = "GOLD"
    print(f"Fixture: date={day}, doctor_id={doctor_id}, doctor={selected.get('name')}, "
          f"consultation_fee={consultation_fee:.2f} EGP, slot_id={slot_id}, "
          f"time={slots[0]['start_time']}, account tag={token}", flush=True)

    call("Invalid registration", "patient", "POST", "/api/patients/register", 400,
         body={}, code="VALIDATION_ERROR")
    call("Invalid insurance", "patient", "POST", "/api/patients/register", 400, code="VALIDATION_ERROR",
         body={**base_account, "email": f"medibook-{token}-invalid@example.test",
               "name": "Invalid Plan Test", "insurance_plan_code": "UNKNOWN"})
    for plan, total, covered in ((None, 646, 0), ("BASIC", 446, 200), (gold, 166, 480), ("STAFF", 346, 300)):
        label = plan or "NONE"
        account = {**base_account, "email": f"medibook-{token}-{label.lower()}@example.test",
                   "name": f"MediBook Integration {label}", "insurance_plan_code": plan}

        def check_registration(data):
            require(type(data.get("patient_id")) is int and data["patient_id"] > 0, "expected generated patient ID")
            require(not {"password_hash", "password"}.intersection(data), "password exposed")
            fields(insurance_plan_code=plan, completed_visits=0)(data)

        data = call(f"Register {label}", "patient", "POST", "/api/patients/register", 201,
                    body=account, check=check_registration)
        patient_id = data["patient_id"]
        patient[label] = patient_id
        print(f"  created {label} patient_id={patient_id}", flush=True)
        reference_quote(checks, patient_id, reference_doctor_id, plan, 0, total, 0, covered)
        quote_for(checks, patient_id, doctor_id, plan, 0, expected_quote(consultation_fee, plan, 0))
        if plan == gold:
            call("Duplicate registration", "patient", "POST", "/api/patients/register", 409,
                 body=account, code="EMAIL_EXISTS")
            login = {"email": account["email"], "password": password}
            call("Login", "patient", "POST", "/api/patients/login", body=login, check=fields(patient_id=patient_id))
            call("Wrong password", "patient", "POST", "/api/patients/login", 401,
                 body={**login, "password": "incorrect-test-password"}, code="INVALID_CREDENTIALS")

    booking_price = expected_quote(consultation_fee, gold, 0)
    patient_id = patient[gold]
    profile = f"/api/patients/{patient_id}"
    appointments = "/api/appointments"
    invoices = "/api/billing/invoices"
    book = {"patient_id": patient_id, "doctor_id": doctor_id, "slot_id": slot_id, "reason": f"Integration {token}"}
    call("Fixture slot starts available", "doctor", "GET", slot_path, check=fields(status="AVAILABLE"))
    if other_doctor_id is None:
        checks.report("BLOCKED", "Doctor/slot mismatch", "sample data needs another doctor")
    else:
        call("Doctor/slot mismatch", "appointment", "POST", appointments + "/book", 400,
             body={**book, "doctor_id": other_doctor_id}, code="VALIDATION_ERROR")

    def booking_check(data, previous_id=None):
        fields(status="CONFIRMED", notification="SENT")(data)
        require(type(data.get("appointment_id")) is int and data["appointment_id"] > 0,
                "expected a generated appointment ID")
        require(data["appointment_id"] != previous_id, "rebooking must create a new appointment")
        fields(doctor_id=doctor_id)(data["doctor"])
        fields(slot_id=slot_id, slot_date=day)(data["slot"])
        for key in ("total", "booking_fee", "insurance_covered"):
            money(data["invoice"], key, booking_price[key])

    first = call("Book available slot", "appointment", "POST", appointments + "/book", 201,
                 body=book, check=booking_check)["appointment_id"]
    print(f"  created appointment_id={first}", flush=True)
    first_path = f"{appointments}/{first}"
    first_invoice = f"{invoices}/{first}"
    call("Appointment by ID", "appointment", "GET", first_path,
         check=fields(patient_id=patient_id, slot_id=slot_id, status="CONFIRMED"))
    call("Duplicate slot booking", "appointment", "POST", appointments + "/book", 409,
         body=book, code="SLOT_NOT_AVAILABLE")
    def check_invoice(data, appointment_id, status):
        fields(status=status, appointment_id=appointment_id, patient_id=patient_id)(data)
        for key, amount in booking_price.items():
            money(data, key, amount)

    call("Invoice is issued", "billing", "GET", first_invoice,
         check=lambda data: check_invoice(data, first, "ISSUED"))
    call("Duplicate invoice rejected", "billing", "POST", invoices, 409,
         body={"appointment_id": first, "doctor_id": doctor_id, "patient_id": patient_id},
         code="INVOICE_ALREADY_EXISTS")
    call("Appointment patient query", "appointment", "GET", appointments, params={"patient_id": patient_id},
         check=lambda data: check_history(data, first, patient_id=patient_id))
    call("Patient history", "patient", "GET", profile + "/appointments",
         check=lambda data: check_history(data, first, patient_id=patient_id))
    call("Doctor/date dashboard", "appointment", "GET", appointments,
         params={"doctor_id": doctor_id, "date": day}, check=lambda data: check_history(data, first, day=day))
    call("Cancel the first booking", "appointment", "PUT", first_path + "/cancel", check=fields(status="CANCELLED"))
    call("Invoice automatically cancelled", "billing", "GET", first_invoice,
         check=lambda data: check_invoice(data, first, "CANCELLED"))
    call("Repeat invoice cancellation", "billing", "PUT", first_invoice + "/cancel", 409, code="INVALID_STATUS")
    call("Repeat appointment cancellation", "appointment", "PUT", first_path + "/cancel", 409, code="INVALID_STATUS")
    call("Cancelled appointment cannot complete", "appointment", "PUT", first_path + "/complete", 409, code="INVALID_STATUS")
    call("Slot is available again", "doctor", "GET", slot_path, check=fields(status="AVAILABLE"))
    second = call("Rebook released slot", "appointment", "POST", appointments + "/book", 201,
                  body=book, check=lambda data: booking_check(data, first))["appointment_id"]
    print(f"  created rebooking appointment_id={second}", flush=True)

    call("Rebooking invoice is issued", "billing", "GET", f"{invoices}/{second}",
         check=lambda data: check_invoice(data, second, "ISSUED"))
    second_path = f"{appointments}/{second}"
    call("Visit count before completion", "patient", "GET", profile, check=fields(completed_visits=0))
    call("Complete rebooked visit", "appointment", "PUT", second_path + "/complete", check=fields(status="COMPLETED"))
    call("Exactly one visit added", "patient", "GET", profile, check=fields(completed_visits=1))
    call("Repeat completion rejected", "appointment", "PUT", second_path + "/complete", 409, code="INVALID_STATUS")
    call("Completed visit cannot cancel", "appointment", "PUT", second_path + "/cancel", 409, code="INVALID_STATUS")
    call("Repeat operations did not add visits", "patient", "GET", profile, check=fields(completed_visits=1))

    def check_messages(rows):
        equal(len(rows), 8, "total notification records")
        for appt, kind in ((first, "CONFIRMED"), (first, "CANCELLED"), (second, "CONFIRMED"), (second, "COMPLETED")):
            matching = [row for row in rows if row["appointment_id"] == appt and row["type"] == kind]
            equal(sorted(row["channel"] for row in matching), ["EMAIL", "SMS"], f"{appt} {kind} channels")
            for row in matching:
                fields(patient_id=patient_id)(row)
                if row["channel"] == "SMS":
                    require("MediBook-26" in row["message"], "SMS missing clinic name")
                if kind == "CONFIRMED":
                    require(f"{booking_price['total']:.2f} EGP" in row["message"],
                            f"{appt} {row['channel']} confirmation missing {booking_price['total']:.2f} EGP")

    call("Eight notification records across the two bookings", "notification", "GET", "/api/notifications",
         params={"patient_id": patient_id}, check=check_messages)
    for visits in range(2, 6):
        call(f"Set up loyalty fixture: visit {visits}", "patient", "PUT", profile + "/visits",
             check=fields(completed_visits=visits))
        if visits in (LOYALTY_THRESHOLD - 1, LOYALTY_THRESHOLD):
            quote_for(checks, patient_id, doctor_id, gold, visits, expected_quote(consultation_fee, gold, visits))
        if visits == LOYALTY_THRESHOLD - 1:
            reference_quote(checks, patient_id, reference_doctor_id, gold, visits, 166, 0, 480)
        elif visits == LOYALTY_THRESHOLD:
            reference_quote(checks, patient_id, reference_doctor_id, gold, visits, 154, 60, 432)

    if fault:
        if len(slots) < 2:
            checks.report("BLOCKED", "Billing compensation", "needs a second untouched fixture slot")
            return
        fault_slot = slots[1]["slot_id"]
        print(f"  compensation fixture slot_id={fault_slot}", flush=True)
        call("Billing unavailable during booking", "fault", "POST", appointments + "/book", 503,
             body={**book, "slot_id": fault_slot}, code="SERVICE_UNAVAILABLE")
        call("Compensation released the slot", "doctor", "GET", f"/api/slots/{fault_slot}",
             check=fields(status="AVAILABLE"))

        def cancelled(data):
            rows = [row for row in data["appointments"] if row["slot_id"] == fault_slot]
            equal(len(rows), 1, "compensation appointment count")
            fields(status="CANCELLED")(rows[0])
        call("Compensation cancelled the appointment", "appointment", "GET", appointments,
             params={"patient_id": patient_id}, check=cancelled)
    else:
        checks.report("SKIP", "Dependency-down compensation", "no isolated fault Appointment URL supplied")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="run only after explicit approval for the target database")
    parser.add_argument("--date", help="reserved test date (YYYY-MM-DD); required with --write")
    parser.add_argument("--fault-appointment-url", help="separate Appointment instance pointing to a down Billing test port")
    parser.add_argument("--list-postman", action="store_true", help="list collection coverage without sending requests")
    args = parser.parse_args()

    collection = json.loads(COLLECTION.read_text(encoding="utf-8"))
    if args.list_postman:
        for request in walk_items(collection["item"]):
            url = request["url"]
            print(request["method"], url["raw"] if isinstance(url, dict) else url)
        return 0

    if args.write:
        try:
            valid_date = args.date and date.fromisoformat(args.date).isoformat() == args.date
        except ValueError:
            valid_date = False
        if not valid_date:
            parser.error("--write requires --date YYYY-MM-DD")
    elif args.date or args.fault_appointment_url:
        parser.error("--date and --fault-appointment-url require --write")

    defaults = {entry["key"]: entry["value"] for entry in collection["variable"]}
    urls = {service: os.getenv(f"{service.upper()}_SERVICE_URL", defaults[f"{service}_url"]).rstrip("/")
            for service in SERVICES}
    if args.fault_appointment_url:
        fault = args.fault_appointment_url.rstrip("/")
        if fault == urls["appointment"]:
            parser.error("the fault Appointment URL must differ from the normal Appointment URL")
        urls["fault"] = fault

    checks = Checks(urls, args.write)
    try:
        fixture = baseline(checks)
        if not args.write:
            checks.report("SKIP", "Write workflow", "no explicit --write approval flag")
        elif fixture is None or checks.counts["FAIL"] or checks.counts["BLOCKED"]:
            checks.report("BLOCKED", "Write workflow", "read-only preflight did not pass; no records written")
        else:
            try:
                workflow(checks, *fixture, args.date, bool(args.fault_appointment_url))
            except CaseStopped:
                checks.report("BLOCKED", "Remaining write workflow", "a prerequisite did not pass; fixture records were not cleaned up")
            except AssertionError as exc:
                checks.report("FAIL", "Write workflow", str(exc))
    finally:
        checks.session.close()

    counts = checks.counts
    print(f"Executed {counts['PASS'] + counts['FAIL']} | passed {counts['PASS']} | failed {counts['FAIL']}"
          f" | skipped {counts['SKIP']} | blocked {counts['BLOCKED']}")
    return int(bool(counts["FAIL"] or counts["BLOCKED"]))


if __name__ == "__main__":
    raise SystemExit(main())
