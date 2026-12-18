
import requests
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from concurrent.futures import ThreadPoolExecutor

from config import Config
from db import get_db_connection


# ==========================================
# TEAM BUSINESS RULES
# ==========================================

BOOKING_FEE = Decimal(20 + Config.TEAM_NUMBER).quantize(Decimal("0.01"))
LOYALTY_THRESHOLD = 3 + (Config.TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_RATE = Decimal("0.10")


# ==========================================
# CUSTOM BILLING ERROR
# ==========================================

class BillingError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


# ==========================================
# MONEY AND VALIDATION HELPERS
# ==========================================

def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def invalid_response(message):
    raise BillingError(
        503,
        "INVALID_SERVICE_RESPONSE",
        message
    )


def get_decimal(value, field_name):
    try:
        result = Decimal(str(value))

        if not result.is_finite():
            raise InvalidOperation

        return result

    except (InvalidOperation, ValueError, TypeError):
        invalid_response(
            f"Invalid {field_name} received from another service."
        )


# ==========================================
# GET DOCTOR INFORMATION
# ==========================================

def get_doctor(doctor_id):
    url = f"{Config.DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}"

    try:
        response = requests.get(
            url,
            timeout=Config.REQUEST_TIMEOUT
        )

    except requests.exceptions.RequestException:
        raise BillingError(
            503,
            "SERVICE_UNAVAILABLE",
            "Doctor Service is unavailable."
        )

    if response.status_code == 404:
        raise BillingError(
            404,
            "NOT_FOUND",
            "Doctor not found."
        )

    if response.status_code != 200:
        raise BillingError(
            503,
            "SERVICE_UNAVAILABLE",
            "Doctor Service returned an error."
        )

    try:
        doctor = response.json()

    except ValueError:
        invalid_response(
            "Doctor Service returned invalid JSON."
        )

    if not isinstance(doctor, dict):
        invalid_response(
            "Doctor Service returned an invalid response."
        )

    if "consultation_fee" not in doctor:
        invalid_response(
            "Doctor Service did not provide a consultation fee."
        )

    consultation_fee = get_decimal(
        doctor["consultation_fee"],
        "consultation fee"
    )

    if consultation_fee < 0:
        invalid_response(
            "Doctor Service returned a negative consultation fee."
        )

    return doctor


# ==========================================
# GET PATIENT INFORMATION
# ==========================================

def get_patient(patient_id):
    url = f"{Config.PATIENT_SERVICE_URL}/api/patients/{patient_id}"

    try:
        response = requests.get(
            url,
            timeout=Config.REQUEST_TIMEOUT
        )

    except requests.exceptions.RequestException:
        raise BillingError(
            503,
            "SERVICE_UNAVAILABLE",
            "Patient Service is unavailable."
        )

    if response.status_code == 404:
        raise BillingError(
            404,
            "NOT_FOUND",
            "Patient not found."
        )

    if response.status_code != 200:
        raise BillingError(
            503,
            "SERVICE_UNAVAILABLE",
            "Patient Service returned an error."
        )

    try:
        patient = response.json()

    except ValueError:
        invalid_response(
            "Patient Service returned invalid JSON."
        )

    if not isinstance(patient, dict):
        invalid_response(
            "Patient Service returned an invalid response."
        )

    if "completed_visits" not in patient:
        invalid_response(
            "Patient Service did not provide completed visits."
        )

    visits = patient["completed_visits"]

    if isinstance(visits, bool) or not isinstance(visits, int) or visits < 0:
        invalid_response(
            "Patient Service returned invalid completed visits."
        )

    plan_code = patient.get("insurance_plan_code")

    if plan_code is not None and (
        not isinstance(plan_code, str) or not plan_code.strip()
    ):
        invalid_response(
            "Patient Service returned an invalid insurance plan code."
        )

    return patient


# ==========================================
# GET INSURANCE PLAN FROM BILLING DATABASE
# ==========================================

def get_insurance_plan(plan_code):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                plan_code,
                plan_name,
                coverage_percent,
                max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
            """,
            (plan_code,)
        )

        return cursor.fetchone()

    except Exception:
        raise BillingError(
            503,
            "SERVICE_UNAVAILABLE",
            "Billing database is currently unavailable."
        )

    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                pass

        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass


# ==========================================
# CALCULATE COMPLETE BILLING
# ==========================================

def calculate_billing(patient_id, doctor_id):

    # 1. Get doctor and patient information
 # Fetch doctor and patient information concurrently
    with ThreadPoolExecutor(max_workers=2) as executor:
        doctor_future = executor.submit(get_doctor, doctor_id)
        patient_future = executor.submit(get_patient, patient_id)

        doctor = doctor_future.result()
        patient = patient_future.result()

    # 2. Get consultation fee
    consultation_fee = money(
        get_decimal(
            doctor["consultation_fee"],
            "consultation fee"
        )
    )

    # 3. Calculate loyalty discount
    completed_visits = patient["completed_visits"]

    if completed_visits >= LOYALTY_THRESHOLD:
        loyalty_discount = money(
            consultation_fee * LOYALTY_DISCOUNT_RATE
        )
    else:
        loyalty_discount = Decimal("0.00")

    # 4. Calculate fee after loyalty discount
    after_discount = money(
        consultation_fee - loyalty_discount
    )

    # 5. Calculate insurance coverage
    plan_code = patient.get("insurance_plan_code")

    insurance_covered = Decimal("0.00")

    if plan_code:
        plan = get_insurance_plan(plan_code)

        if plan is None:
            raise BillingError(
                503,
                "INVALID_INSURANCE_DATA",
                "Patient has an insurance plan that does not exist."
            )

        coverage_percent = get_decimal(
            plan["coverage_percent"],
            "insurance coverage percentage"
        )

        max_coverage = get_decimal(
            plan["max_coverage"],
            "maximum insurance coverage"
        )

        if coverage_percent < 0 or coverage_percent > 100:
            raise BillingError(
                503,
                "INVALID_INSURANCE_DATA",
                "Insurance coverage percentage must be between 0 and 100."
            )

        if max_coverage < 0:
            raise BillingError(
                503,
                "INVALID_INSURANCE_DATA",
                "Maximum insurance coverage cannot be negative."
            )

        max_coverage = money(max_coverage)

        insurance_covered = money(
            after_discount * coverage_percent / Decimal("100")
        )

        # Apply maximum insurance coverage
        insurance_covered = min(
            insurance_covered,
            max_coverage
        )

    # 6. Add booking fee
    booking_fee = BOOKING_FEE

    # 7. Calculate final amount
    total = money(
        after_discount - insurance_covered + booking_fee
    )

    # 8. Return billing breakdown
    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": consultation_fee,
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan_code,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total
    }
