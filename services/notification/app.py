import sys
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
import requests
from concurrent.futures import ThreadPoolExecutor
import threading
from requests.adapters import HTTPAdapter

from config import (
    DB_CONFIG,
    CLINIC_NAME,
    APPOINTMENT_SERVICE_URL,
    DOCTOR_SERVICE_URL,
    BILLING_SERVICE_URL,
    PATIENT_SERVICE_URL,
    REQUEST_TIMEOUT
)

# Names such as Arabic text would crash print() on a Windows console.
# This makes the console accept any character instead of raising an error.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

app = Flask(__name__)

thread_local = threading.local()


def get_http_session():

    if not hasattr(thread_local, "session"):

        session = requests.Session()

        adapter = HTTPAdapter(
            pool_connections=5,
            pool_maxsize=5,
            max_retries=0
        )

        session.mount("http://", adapter)

        thread_local.session = session

    return thread_local.session

# --------------------------------------------------
# 1. HELPER FUNCTIONS
# --------------------------------------------------

def error_response(code, message, status_code):
    """
    Returns errors in the standard JSON format
    required by the project.
    """
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


def get_service_data(url, service_name):
    """
    Sends a GET request to another microservice.

    The timeout is 3 seconds, as required by the assignment.
    """

    try:
        response = get_http_session().get(
            url,
            timeout=REQUEST_TIMEOUT
        )

        if response.status_code == 404:
            return None, (
                "NOT_FOUND",
                f"{service_name} could not find the requested record.",
                404
            )

        if response.status_code >= 500:
            return None, (
                "SERVICE_UNAVAILABLE",
                f"{service_name} is currently unavailable.",
                503
            )

        if not response.ok:
            return None, (
                "SERVICE_UNAVAILABLE",
                f"{service_name} returned an unexpected response.",
                503
            )

        return response.json(), None

    except requests.exceptions.Timeout:
        return None, (
            "SERVICE_UNAVAILABLE",
            f"{service_name} request timed out.",
            503
        )

    except requests.exceptions.RequestException:
        return None, (
            "SERVICE_UNAVAILABLE",
            f"Could not connect to {service_name}.",
            503
        )

    except ValueError:
        return None, (
            "SERVICE_UNAVAILABLE",
            f"{service_name} returned invalid JSON.",
            503
        )


def get_database_connection():
    """
    Creates a connection to our MySQL database.
    """

    return mysql.connector.connect(**DB_CONFIG)


def format_time(value):
    """
    Converts a time value into HH:MM format.
    """

    return str(value)[:5]


def format_date(value):
    """
    Converts a date value into YYYY-MM-DD format.
    """

    return str(value)

# --------------------------------------------------
# JSON ERROR HANDLERS (never answer with an HTML page)
# --------------------------------------------------

@app.errorhandler(404)
def not_found(error):
    return error_response(
        "NOT_FOUND",
        "The requested endpoint was not found.",
        404
    )


@app.errorhandler(405)
def method_not_allowed(error):
    return error_response(
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not allowed for this endpoint.",
        405
    )


@app.errorhandler(Exception)
def unexpected_error(error):
    if isinstance(error, HTTPException):
        return error_response(
            error.name.upper().replace(" ", "_"),
            error.description,
            error.code
        )

    app.logger.exception("Unexpected error: %s", error)

    return error_response(
        "INTERNAL_SERVER_ERROR",
        "An unexpected server error occurred.",
        500
    )


# --------------------------------------------------
# 2. HEALTH CHECK
# --------------------------------------------------

@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "service": "notification",
        "status": "UP"
    }), 200


# --------------------------------------------------
# 3. SEND NOTIFICATION
# --------------------------------------------------

@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True)

    # Validate the request body.
    if not isinstance(data, dict):
        return error_response(
            "VALIDATION_ERROR",
            "Request body must contain appointment_id and type.",
            400
        )

    appointment_id = data.get("appointment_id")
    notification_type = data.get("type")

    if (
        isinstance(appointment_id, bool)
        or not isinstance(appointment_id, int)
        or appointment_id <= 0
    ):
        return error_response(
            "VALIDATION_ERROR",
            "appointment_id must be a positive integer.",
            400
        )

    allowed_types = [
        "CONFIRMED",
        "CANCELLED",
        "COMPLETED",
        "RESCHEDULED"
    ]

    if notification_type not in allowed_types:
        return error_response(
            "VALIDATION_ERROR",
            "type must be CONFIRMED, CANCELLED, COMPLETED, or RESCHEDULED.",
            400
        )

    # --------------------------------------------------
    # STEP 1: Get appointment information.
    # --------------------------------------------------

    appointment, error = get_service_data(
        f"{APPOINTMENT_SERVICE_URL}/api/appointments/{appointment_id}",
        "Appointment Service"
    )

    if error:
        return error_response(*error)

    patient_id = appointment.get("patient_id")
    doctor_id = appointment.get("doctor_id")
    slot_id = appointment.get("slot_id")

    if not all([patient_id, doctor_id, slot_id]):
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Appointment Service returned incomplete appointment information.",
            503
        )

    # --------------------------------------------------
    # STEP 2: Get the remaining information concurrently.
    # --------------------------------------------------

    with ThreadPoolExecutor(max_workers=4) as executor:

        # Request patient information.
        patient_future = executor.submit(
            get_service_data,
            f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
            "Patient Service"
        )

        # Request doctor information.
        doctor_future = executor.submit(
            get_service_data,
            f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
            "Doctor & Schedule Service"
        )

        # Request slot information.
        slot_future = executor.submit(
            get_service_data,
            f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}",
            "Doctor & Schedule Service"
        )

        # Request invoice information only for confirmed appointments.
        invoice_future = None

        if notification_type == "CONFIRMED":
            invoice_future = executor.submit(
                get_service_data,
                f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}",
                "Billing Service"
            )

        # Wait for the responses.
        patient, error = patient_future.result()

        if error:
            return error_response(*error)

        doctor, error = doctor_future.result()

        if error:
            return error_response(*error)

        slot, error = slot_future.result()

        if error:
            return error_response(*error)

        invoice = None

        if invoice_future:
            invoice, error = invoice_future.result()

            if error:
                return error_response(*error)

    # --------------------------------------------------
    # STEP 3: Validate the retrieved information.
    # --------------------------------------------------

    patient_name = patient.get("name")
    patient_email = patient.get("email")
    patient_phone = patient.get("phone")

    if not all([patient_name, patient_email, patient_phone]):
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Patient Service returned incomplete patient information.",
            503
        )

    doctor_name = doctor.get("name")
    room = doctor.get("room")

    if not all([doctor_name, room]):
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Doctor Service returned incomplete doctor information.",
            503
        )

    slot_date = slot.get("slot_date")
    start_time = slot.get("start_time")

    if not all([slot_date, start_time]):
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Doctor Service returned incomplete slot information.",
            503
        )

    slot_date = format_date(slot_date)
    start_time = format_time(start_time)

    # --------------------------------------------------
    # STEP 4: Get invoice total for confirmations only.
    # --------------------------------------------------

    amount_due = None

    if notification_type == "CONFIRMED":

        amount_due = invoice.get("total")

        if amount_due is None:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Billing Service did not return the invoice total.",
                503
            )

        amount_due = float(amount_due)

    # --------------------------------------------------
    # STEP 6: Build the email and SMS messages.
    # --------------------------------------------------

    if notification_type == "CONFIRMED":

        subject = (
            f"[{CLINIC_NAME}] Appointment #{appointment_id} confirmed"
        )

        email_message = (
            f"Dear {patient_name}, your appointment with "
            f"{doctor_name} is on {slot_date} at {start_time}, "
            f"room {room}. Amount due: {amount_due:.2f} EGP."
        )

        sms_message = (
            f"{CLINIC_NAME}: Appt #{appointment_id} confirmed "
            f"{slot_date} {start_time}. Pay {amount_due:.2f} EGP."
        )

    elif notification_type == "CANCELLED":

        subject = (
            f"[{CLINIC_NAME}] Appointment #{appointment_id} cancelled"
        )

        email_message = (
            f"Dear {patient_name}, your appointment with "
            f"{doctor_name} on {slot_date} at {start_time} "
            f"has been cancelled."
        )

        sms_message = (
            f"{CLINIC_NAME}: Appt #{appointment_id} "
            f"with {doctor_name} has been cancelled."
        )

    elif notification_type == "COMPLETED":

        subject = (
            f"[{CLINIC_NAME}] Appointment #{appointment_id} completed"
        )

        email_message = (
            f"Dear {patient_name}, your appointment with "
            f"{doctor_name} on {slot_date} at {start_time} "
            f"has been marked as completed. Thank you for visiting us."
        )

        sms_message = (
            f"{CLINIC_NAME}: Appt #{appointment_id} "
            f"with {doctor_name} has been completed. Thank you!"
        )

    else:  # RESCHEDULED

        subject = (
            f"[{CLINIC_NAME}] Appointment #{appointment_id} rescheduled"
        )

        email_message = (
            f"Dear {patient_name}, your appointment with "
            f"{doctor_name} has been rescheduled to "
            f"{slot_date} at {start_time}, room {room}."
        )

        sms_message = (
            f"{CLINIC_NAME}: Appt #{appointment_id} rescheduled "
            f"to {slot_date} at {start_time}."
        )

    # --------------------------------------------------
    # STEP 7: Print EMAIL and SMS to the console.
    # --------------------------------------------------

    print("\n" + "=" * 50)

    print(f"EMAIL TO: {patient_email}")
    print(f"Subject: {subject}")
    print(f"Body: {email_message}")

    print("-" * 50)

    print(f"SMS TO: {patient_phone} | {sms_message}")

    print("=" * 50 + "\n")

    # --------------------------------------------------
    # STEP 8: Save both notifications in MySQL.
    # --------------------------------------------------

    connection = None
    cursor = None

    try:

        connection = get_database_connection()

        cursor = connection.cursor()

        notifications = [
            (
                appointment_id,
                patient_id,
                "EMAIL",
                notification_type,
                email_message
            ),
            (
                appointment_id,
                patient_id,
                "SMS",
                notification_type,
                sms_message
            )
        ]

        sql = """
            INSERT INTO notification_log
            (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.executemany(sql, notifications)

        connection.commit()
    
        return jsonify({
            "logged": 2
        }), 201

    except mysql.connector.Error:

        if connection:
            connection.rollback()

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not save notifications to the database.",
            503
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# --------------------------------------------------
# 4. GET PATIENT NOTIFICATION HISTORY
# --------------------------------------------------

@app.route("/api/notifications", methods=["GET"])
def get_notifications():

    patient_id = request.args.get("patient_id")

    # patient_id is required.
    if not patient_id:
        return error_response(
            "VALIDATION_ERROR",
            "patient_id is required.",
            400
        )

    try:
        patient_id = int(patient_id)

        if patient_id <= 0:
            raise ValueError

    except ValueError:
        return error_response(
            "VALIDATION_ERROR",
            "patient_id must be a positive integer.",
            400
        )

    connection = None
    cursor = None

    try:

        connection = get_database_connection()

        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                notification_id,
                appointment_id,
                patient_id,
                channel,
                type,
                message,
                sent_at
            FROM notification_log
            WHERE patient_id = %s
            ORDER BY sent_at DESC, notification_id DESC
        """

        cursor.execute(sql, (patient_id,))

        notifications = cursor.fetchall()

        # Convert datetime values into JSON-compatible strings.
        for notification in notifications:

            if notification["sent_at"]:
                notification["sent_at"] = (
                    notification["sent_at"].isoformat()
                )

        return jsonify(notifications), 200

    except mysql.connector.Error:

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not retrieve notifications from the database.",
            503
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# --------------------------------------------------
# 5. RUN THE SERVICE
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5005,
        debug=False
    )
