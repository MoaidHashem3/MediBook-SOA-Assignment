"""Booking workflow of the Appointment Service (Person 3).

    POST /api/appointments/book        (assignment section 6.1)

Steps, in order:
    1. validate the request body                               -> 400
    2. the patient exists (Patient Service)                    -> 404
    3. the slot exists and belongs to that doctor              -> 404 / 400
       (+ read the doctor, because the response contains the doctor's name and room)
    4. reserve the slot (Doctor Service, one atomic update)    -> 409 SLOT_NOT_AVAILABLE
    5. insert the appointment as CONFIRMED (our own table)
    6. create the invoice (Billing Service)
         if steps 5 or 6 fail -> UNDO: appointment CANCELLED + slot released -> 503
    7. send the confirmation (Notification Service)
         if this fails the booking still succeeds: "notification": "FAILED"
    8. answer 201

Steps 1-3 only READ, so a failure there needs no undo. From step 4 on we change
data, so from there on any failure must leave nothing half-done.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from flask import Blueprint, current_app, jsonify, request
import mysql.connector
from werkzeug.exceptions import HTTPException
import appointment_repository as repo
import service_clients as clients
booking_bp = Blueprint("booking", __name__)
MAX_REASON_LENGTH = 255  # appointments.reason is VARCHAR(255)

# One error format


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


@booking_bp.errorhandler(ApiError)
def handle_api_error(e):
    return error_response(e.status, e.code, e.message)


@booking_bp.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    current_app.logger.error("Database error: %s", e)
    return error_response(503, "SERVICE_UNAVAILABLE", "Appointment database is temporarily unavailable")


@booking_bp.errorhandler(Exception)
def handle_unexpected(e):
    # Safety net: whatever goes wrong inside this blueprint, answer JSON, never HTML.
    if isinstance(e, HTTPException):
        return error_response(e.code, "HTTP_ERROR", e.description)
    current_app.logger.exception("Unexpected error in the booking workflow")
    return error_response(500, "INTERNAL_SERVER_ERROR", "An unexpected server error occurred")


# ----------------------------------------------------------------------------
# Step 1: validation
# ----------------------------------------------------------------------------
def parse_booking_request():
    """Return (patient_id, doctor_id, slot_id, reason) or raise ApiError 400."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "VALIDATION_ERROR",
                       "Request body must be a JSON object")

    missing = [f for f in ("patient_id", "doctor_id",
                           "slot_id", "reason") if f not in data]
    if missing:
        raise ApiError(400, "VALIDATION_ERROR",
                       "Missing field(s): " + ", ".join(missing))

    ids = {}
    for field in ("patient_id", "doctor_id", "slot_id"):
        value = data[field]
        # bool is a subclass of int in Python, so True/False must be rejected explicitly
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ApiError(400, "VALIDATION_ERROR",
                           "%s must be a positive integer" % field)
        ids[field] = value

    reason = data["reason"]
    if not isinstance(reason, str):
        raise ApiError(400, "VALIDATION_ERROR", "reason must be text")
    reason = reason.strip()
    if len(reason) > MAX_REASON_LENGTH:
        raise ApiError(400, "VALIDATION_ERROR",
                       "reason must be at most %d characters" % MAX_REASON_LENGTH)

    return ids["patient_id"], ids["doctor_id"], ids["slot_id"], reason

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def money(value):
    """Money must be a JSON number with 2 decimals (ground rule 2).

    Flask turns a Python Decimal into a STRING ("135.00"), so if Billing sends
    strings we convert them here. Returns None if the value is missing or not a number.
    """
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        return None


def undo_booking(slot_id, appointment_id, invoice_creation_attempted=False):
    """
    Compensation:
    1. Cancel the appointment.
    2. Release the reserved slot.
    3. Cancel the invoice if invoice creation was attempted.

    Each operation is attempted independently so one failure
    does not prevent the remaining compensation operations.
    """

    ok = True

    # 1. Cancel the appointment
    if appointment_id is not None:
        try:
            repo.update_appointment_status(
                appointment_id,
                "CANCELLED"
            )

        except Exception:
            ok = False

            current_app.logger.exception(
                "COMPENSATION FAILED: appointment %s could not be set to CANCELLED",
                appointment_id
            )

    # 2. Release the reserved slot
    try:
        clients.release_slot(slot_id)

    except Exception:
        ok = False

        current_app.logger.exception(
            "COMPENSATION FAILED: slot %s could not be released",
            slot_id
        )

    # 3. Cancel the invoice if its creation was attempted
    if invoice_creation_attempted and appointment_id is not None:
        try:
            clients.cancel_invoice(appointment_id)

        except Exception:
            ok = False

            current_app.logger.exception(
                "COMPENSATION FAILED: invoice for appointment %s could not be cancelled",
                appointment_id
            )

    return ok

# ----------------------------------------------------------------------------
# The endpoint
# ----------------------------------------------------------------------------


@booking_bp.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    # Step 1
    patient_id, doctor_id, slot_id, reason = parse_booking_request()

    # Steps 2-3: read-only checks. Nothing has changed yet, so nothing to undo.
    try:
        if clients.get_patient(patient_id) is None:
            raise ApiError(404, "NOT_FOUND",
                           "Patient %d not found" % patient_id)

        slot = clients.get_slot(slot_id)
        if slot is None:
            raise ApiError(404, "NOT_FOUND", "Slot %d not found" % slot_id)
        if slot.get("doctor_id") != doctor_id:
            raise ApiError(400, "VALIDATION_ERROR",
                           "Slot %d does not belong to doctor %d" % (slot_id, doctor_id))

        # Needed for the response (doctor name and room); the slot check above
        # already proves the doctor exists, but we still handle None to be safe.
        doctor = clients.get_doctor(doctor_id)
        if doctor is None:
            raise ApiError(404, "NOT_FOUND", "Doctor %d not found" % doctor_id)
    except clients.ServiceUnavailable as exc:
        raise ApiError(503, "SERVICE_UNAVAILABLE", str(exc))

    # Step 4: reserve the slot. Doctor Service does this in one atomic UPDATE.
    try:
        outcome = clients.reserve_slot(slot_id)
    except clients.ServiceUnavailable as exc:
        raise ApiError(503, "SERVICE_UNAVAILABLE", str(exc))
    if outcome == "TAKEN":
        raise ApiError(409, "SLOT_NOT_AVAILABLE",
                       "Slot %d is already booked" % slot_id)
    if outcome == "NOT_FOUND":
        raise ApiError(404, "NOT_FOUND", "Slot %d not found" % slot_id)

    # Steps 5-6: the slot is now BOOKED. From here on ANY failure must be undone,
    # so a slot is never left BOOKED without an appointment, and an appointment
    # never stays CONFIRMED without an invoice.
    appointment_id = None
    invoice_creation_attempted = False

    try:
        # Step 5: Create the appointment
        appointment = repo.create_appointment(
            patient_id,
            doctor_id,
            slot_id,
            reason
        )

        appointment_id = appointment["appointment_id"]

        # Step 6: Create the invoice
        # Set this BEFORE calling Billing because Billing might
        # successfully create the invoice even if our request times out.
        invoice_creation_attempted = True

        invoice = clients.create_invoice(
            appointment_id,
            patient_id,
            doctor_id
        )

    except Exception as exc:

        if isinstance(exc, clients.ServiceUnavailable):
            current_app.logger.warning(
                "Booking undone (slot %s): %s",
                slot_id,
                exc
            )

            reason_text = str(exc)

        else:
            current_app.logger.exception(
                "Booking undone (slot %s): unexpected error",
                slot_id
            )

            reason_text = "The booking could not be completed"

        # Undo appointment, slot reservation, and invoice if attempted
        fully_undone = undo_booking(
            slot_id,
            appointment_id,
            invoice_creation_attempted
        )

        if fully_undone:
            reason_text += ". Nothing was booked and the slot is free again."

        else:
            reason_text += ". The booking could not be fully undone; please contact the clinic."

        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            reason_text
        )

    # Step 7: the notification may fail without failing the booking.
    sent = clients.send_notification(appointment_id, "CONFIRMED")

    # Step 8
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor.get("doctor_id"),
            "name": doctor.get("name"),
            "room": doctor.get("room"),
        },
        "slot": {
            "slot_id": slot.get("slot_id"),
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time"),
        },
        "invoice": {
            "total": money(invoice.get("total")),
            "insurance_covered": money(invoice.get("insurance_covered")),
            "booking_fee": money(invoice.get("booking_fee")),
        },
        "notification": "SENT" if sent else "FAILED",
    }), 201


# ----------------------------------------------------------------------------
# Cancel (section 6.2) and complete (section 6.3)
# ----------------------------------------------------------------------------
def change_status(appointment_id, new_status):
    """Load the appointment and move it from CONFIRMED to new_status (404 / 409)."""
    appointment = repo.get_appointment_by_id(appointment_id)
    if appointment is None:
        raise ApiError(404, "NOT_FOUND",
                       "Appointment %d not found" % appointment_id)
    if not repo.change_status_if_confirmed(appointment_id, new_status):
        raise ApiError(409, "INVALID_STATUS",
                       "Appointment %d is not CONFIRMED" % appointment_id)
    return appointment


def appointment_response(appointment_id):
    result = dict(repo.get_appointment_by_id(appointment_id))
    for field in ("created_at", "updated_at"):
        if result.get(field) is not None:
            result[field] = result[field].isoformat(sep=" ")
    return jsonify(result), 200


def restore_appointment(appointment, slot_released):
    """Undo a cancel that could not be finished."""
    try:
        outcome = clients.reserve_slot(appointment["slot_id"])
    except clients.ServiceUnavailable:
        outcome = None
    # If we had freed the slot and cannot take it back, stay CANCELLED:
    # two appointments must never share one slot.
    if slot_released and outcome != "RESERVED":
        current_app.logger.error("Could not restore appointment %s",
                                 appointment["appointment_id"])
        return False
    repo.update_appointment_status(appointment["appointment_id"], "CONFIRMED")
    return True


@booking_bp.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    appointment = change_status(appointment_id, "CANCELLED")

    slot_released = False
    try:
        clients.release_slot(appointment["slot_id"])
        slot_released = True
        clients.cancel_invoice(appointment_id)
    except clients.ServiceUnavailable as exc:
        if restore_appointment(appointment, slot_released):
            message = "%s. The appointment was not cancelled, please try again." % exc
        else:
            message = "%s. Please contact the clinic about this cancellation." % exc
        raise ApiError(503, "SERVICE_UNAVAILABLE", message)

    clients.send_notification(appointment_id, "CANCELLED")  # may fail
    return appointment_response(appointment_id)


@booking_bp.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    appointment = change_status(appointment_id, "COMPLETED")

    try:
        clients.add_visit(appointment["patient_id"])
    except clients.ServiceUnavailable as exc:
        repo.update_appointment_status(appointment_id, "CONFIRMED")
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "%s. The appointment was not completed, please try again." % exc)

    clients.send_notification(appointment_id, "COMPLETED")  # may fail
    return appointment_response(appointment_id)
