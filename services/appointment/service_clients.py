"""Calls from the Appointment Service to the other services (Person 3).

Rules from the assignment (ground rule 5):
  * every call uses `requests` with timeout=config.REQUEST_TIMEOUT (3 seconds)
  * if the other service is down or too slow we raise ServiceUnavailable,
    which the booking code turns into a clean 503 SERVICE_UNAVAILABLE
  * we never crash and never pass an HTML error page on to the caller

Each function below hides the HTTP details and returns something simple.
"""
import logging

import requests

import config

log = logging.getLogger("appointment.clients")


class ServiceUnavailable(Exception):
    """Another service is down, timed out, or answered with something unexpected."""


# ----------------------------------------------------------------------------
# Low-level helpers
# ----------------------------------------------------------------------------
def _request(service, method, url, json_body=None):
    """Send one HTTP request. Returns (status_code, parsed_json_or_None).

    Any HTTP answer (even 404 or 500) is returned to the caller to interpret.
    Only 'could not reach it / took longer than the timeout' raises.
    """
    try:
        resp = requests.request(
            method, url, json=json_body, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException as exc:
        log.exception(
            "%s service request failed: %s %s",
            service,
            method,
            url
        )

        raise ServiceUnavailable(
            "%s service is unavailable: %s" % (service, str(exc))
        )
    try:
        body = resp.json()
    except ValueError:
        body = None  # for example an HTML error page: we never forward it
    return resp.status_code, body


def _error_code(body):
    """The code inside our standard error body, or None if it is not in that format."""
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"].get("code")
    return None


def _unexpected(service, status):
    log.warning("%s service gave an unexpected answer: HTTP %s",
                service, status)
    return ServiceUnavailable("%s service returned an unexpected answer (HTTP %s)" % (service, status))


# ----------------------------------------------------------------------------
# Patient Service
# ----------------------------------------------------------------------------
def get_patient(patient_id):
    """GET /api/patients/{id}  ->  the patient dict, or None if it does not exist."""
    status, body = _request("Patient", "GET",
                            "%s/api/patients/%d" % (config.PATIENT_SERVICE_URL, patient_id))
    if status == 200 and isinstance(body, dict):
        return body
    if status == 404 and _error_code(body) == "NOT_FOUND":
        return None
    raise _unexpected("Patient", status)


def add_visit(patient_id):
    """PUT /api/patients/{id}/visits.  Raises ServiceUnavailable unless it worked."""
    status, _ = _request("Patient", "PUT",
                         "%s/api/patients/%d/visits" % (config.PATIENT_SERVICE_URL, patient_id))
    if status != 200:
        raise _unexpected("Patient", status)


# ----------------------------------------------------------------------------
# Doctor & Schedule Service
# ----------------------------------------------------------------------------
def get_slot(slot_id):
    """GET /api/slots/{id}  ->  the slot dict, or None if it does not exist."""
    status, body = _request("Doctor & Schedule", "GET",
                            "%s/api/slots/%d" % (config.DOCTOR_SERVICE_URL, slot_id))
    if status == 200 and isinstance(body, dict):
        return body
    if status == 404 and _error_code(body) == "NOT_FOUND":
        return None
    raise _unexpected("Doctor & Schedule", status)


def get_doctor(doctor_id):
    """GET /api/doctors/{id}  ->  the doctor dict, or None if it does not exist."""
    status, body = _request("Doctor & Schedule", "GET",
                            "%s/api/doctors/%d" % (config.DOCTOR_SERVICE_URL, doctor_id))
    if status == 200 and isinstance(body, dict):
        return body
    if status == 404 and _error_code(body) == "NOT_FOUND":
        return None
    raise _unexpected("Doctor & Schedule", status)


def reserve_slot(slot_id):
    """PUT /api/slots/{id}/reserve.

    Returns "RESERVED", "TAKEN" (someone else booked it first: 409) or "NOT_FOUND".
    The Doctor Service does the reservation in ONE atomic UPDATE, so two patients
    can never both get "RESERVED" for the same slot.
    """
    status, body = _request("Doctor & Schedule", "PUT",
                            "%s/api/slots/%d/reserve" % (config.DOCTOR_SERVICE_URL, slot_id))
    if status == 200:
        return "RESERVED"
    if status == 409 and _error_code(body) == "SLOT_NOT_AVAILABLE":
        return "TAKEN"
    if status == 404 and _error_code(body) == "NOT_FOUND":
        return "NOT_FOUND"
    raise _unexpected("Doctor & Schedule", status)


def release_slot(slot_id):
    """PUT /api/slots/{id}/release.  Returns nothing; raises if the slot may still be BOOKED."""
    status, body = _request("Doctor & Schedule", "PUT",
                            "%s/api/slots/%d/release" % (config.DOCTOR_SERVICE_URL, slot_id))
    if status == 200:
        return
    if status == 409 and _error_code(body) == "INVALID_STATUS":
        return  # it was already AVAILABLE, so there is nothing to undo
    raise _unexpected("Doctor & Schedule", status)


# ----------------------------------------------------------------------------
# Billing Service
# ----------------------------------------------------------------------------
def create_invoice(appointment_id, patient_id, doctor_id):
    """POST /api/billing/invoices  ->  the invoice dict.

    Raises ServiceUnavailable on ANY failure (down, timeout, 4xx, 5xx): the booking
    must be undone whenever no invoice exists (assignment section 6.1, step 6).
    """
    status, body = _request("Billing", "POST", "%s/api/billing/invoices" % config.BILLING_SERVICE_URL,
                            {"appointment_id": appointment_id,
                             "patient_id": patient_id,
                             "doctor_id": doctor_id})
    if 200 <= status < 300 and isinstance(body, dict):
        return body
    raise _unexpected("Billing", status)


def cancel_invoice(appointment_id):
    """
    Ask Billing Service to cancel the invoice belonging to an appointment.

    Returns True if the invoice was cancelled or no invoice exists.
    Raises ServiceUnavailable if Billing cannot complete the operation.
    """

    url = (
        f"{config.BILLING_SERVICE_URL}"
        f"/api/billing/invoices/{appointment_id}/cancel"
    )

    try:
        response = requests.put(
            url,
            timeout=config.REQUEST_TIMEOUT
        )

    except requests.exceptions.RequestException as exc:
        raise ServiceUnavailable(
            "Billing Service is unavailable while cancelling the invoice."
        ) from exc

    # Invoice does not exist, so there is nothing to cancel.
    # 409 means it is already cancelled, for example after a retry.
    if response.status_code in (404, 409):
        return True

    if response.status_code != 200:
        raise ServiceUnavailable(
            "Billing Service could not cancel the invoice."
        )

    return True


# ----------------------------------------------------------------------------
# Notification Service
# ----------------------------------------------------------------------------
def send_notification(appointment_id, notification_type):
    """POST /api/notifications/send.  Returns True if it worked, False otherwise.

    Never raises: a failed notification must NOT fail the booking (step 7).
    """
    try:
        status, _ = _request("Notification", "POST",
                             "%s/api/notifications/send" % config.NOTIFICATION_SERVICE_URL,
                             {"appointment_id": appointment_id, "type": notification_type})
    except ServiceUnavailable:
        return False
    return 200 <= status < 300
