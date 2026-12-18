"""Patient Service (port 5004).
Owns the `patients` table. Phase 1 endpoints:
    GET  /health
    POST /api/patients/register
    POST /api/patients/login
    GET  /api/patients/<id>
    PUT  /api/patients/<id>/visits

Calls: Billing (plan check on register). Called by: JSP app, Appointment.
"""
import re  # Validates phone numbers
from contextlib import contextmanager  # Opens and closes database connections
from urllib.parse import quote  # Encodes URL values
import mysql.connector  # Connects Python to MySQL
import requests  # Sends HTTP request ,communicates with Billing
from flask import Flask, jsonify, request  # Sends responses to clients
from mysql.connector import errorcode  # Identifies duplicate database entries
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import config

app = Flask(__name__)

PHONE_RE = re.compile(r"01[0-9]{9}")

# Never select password_hash for anything that is returned to a client.
PUBLIC_COLUMNS = "patient_id, name, email, phone, insurance_plan_code, completed_visits"

# ----------------------------------------------------------------------------
# One error format (ground rule 3)
# ----------------------------------------------------------------------------


class ApiError(Exception):  # class creates our own type of error.
    def __init__(self, status, code, message):
        # send this message to the original Exception class so it can initialize the exception properly to allows Python to use the message as the exception's standard message.
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message

# This function creates the standard JSON format for errors


def error_response(status, code, message):
    # It converts Python data into a JSON HTTP response
    return jsonify({"error": {"code": code, "message": message}}), status

# ApiError does not send a response itself. It only represents the error and carries its information. The error handler sends the response.


# This function handles errors that we deliberately raise ourselves
@app.errorhandler(ApiError)
def handle_api_error(e):
    return error_response(e.status, e.code, e.message)


# This function handles errors related to MySQL
@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    # Our own database is unreachable or failed: never crash, never send HTML.
    # prints a database error message in the server's logs when something goes wrong with the database
    app.logger.error("Database error: %s", e)
    return error_response(503, "SERVICE_UNAVAILABLE", "Database is unavailable")


@app.errorhandler(Exception)
def handle_any_exception(e):
    if isinstance(e, HTTPException):  # 404 unknown URL, 405 wrong method, ...
        codes = {400: "VALIDATION_ERROR",
                 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
        return error_response(e.code, codes.get(e.code, "HTTP_ERROR"), e.description)
    app.logger.exception("Unexpected error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected server error")


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
@contextmanager
def db_cursor():
    """Open a connection + dict cursor, always close them."""
    conn = mysql.connector.connect(
        **config.DB_CONFIG)  # Open the database connection
    # A cursor is an object that allows Python to execute SQL commands against the database.
    cursor = conn.cursor(dictionary=True)
    try:
        # yield: temporarily suspends the function's execution and sends the values of conn and cursor back to the caller. The caller can then use these values to interact with the database.
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()


def get_body():  # Get the JSON information sent by the frontend and make sure it is in the correct format
    # silent=True: if the body is not valid JSON, it returns None instead of  error
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "VALIDATION_ERROR",
                       "Request body must be a JSON object")
    return data


def require_text(data, field, max_len=None):
    """Return the stripped string value of `field`, or raise 400 if missing/empty."""
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, "VALIDATION_ERROR", "%s is required" % field)
    value = value.strip()
    if max_len is not None and len(value) > max_len:
        raise ApiError(400, "VALIDATION_ERROR",
                       "%s must be at most %d characters" % (field, max_len))
    return value


def patient_json(row):
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }


def fetch_patient(cursor, patient_id):
    cursor.execute("SELECT " + PUBLIC_COLUMNS +
                   " FROM patients WHERE patient_id = %s", (patient_id,))
    return cursor.fetchone()


def check_plan_exists(plan_code):
    """Ask the Billing Service whether the insurance plan exists."""
    url = "%s/api/billing/plans/%s" % (config.BILLING_URL,
                                       quote(plan_code, safe=""))
    try:
        # This sends an actual HTTP GET request to the Billing Service
        resp = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    # "If the request fails because of a request-related problem, execute the code inside except."
    except requests.exceptions.RequestException:
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Billing service is unavailable")
    if resp.status_code == 200:
        return
    if resp.status_code == 404:
        raise ApiError(400, "VALIDATION_ERROR",
                       "Insurance plan '%s' does not exist" % plan_code)
    raise ApiError(503, "SERVICE_UNAVAILABLE",
                   "Billing service returned an error")
# ----------------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------------


@app.route("/health", methods=["GET"])
def health():  # Patient Service is running?
    # jsonify(): converts a Python dictionary into a JSON HTTP response
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.route("/api/patients/register", methods=["POST"])
def register():
    data = get_body()

    name = require_text(data, "name", 100)
    email = require_text(data, "email", 100)
    phone = require_text(data, "phone", 20)
    password = data.get("password")

    if "@" not in email:
        raise ApiError(400, "VALIDATION_ERROR", "email must contain @")
    if not PHONE_RE.fullmatch(phone):
        raise ApiError(400, "VALIDATION_ERROR",
                       "phone must be 11 digits and start with 01")
    if not isinstance(password, str) or len(password) < 6:
        raise ApiError(400, "VALIDATION_ERROR",
                       "password must be at least 6 characters")

    # insurance_plan_code is optional: missing, null or "" all mean "no insurance"
    plan_code = data.get("insurance_plan_code")
    if plan_code is None or (isinstance(plan_code, str) and not plan_code.strip()):
        plan_code = None
    elif isinstance(plan_code, str):
        plan_code = plan_code.strip()
        if len(plan_code) > 20:
            raise ApiError(400, "VALIDATION_ERROR",
                           "insurance_plan_code is too long")
        check_plan_exists(plan_code)  # 400 if unknown, 503 if Billing is down
    else:
        raise ApiError(400, "VALIDATION_ERROR",
                       "insurance_plan_code must be text")

    password_hash = generate_password_hash(password)

    with db_cursor() as (conn, cursor):
        try:
            cursor.execute(
                "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
                "VALUES (%s, %s, %s, %s, %s)",
                (name, email, phone, password_hash, plan_code),
            )
            conn.commit()
        except mysql.connector.IntegrityError as e:
            # The UNIQUE constraint on email is the real guard (also safe if two
            # people register the same email at the same moment).
            # errorcode.ER_DUP_ENTRY: A predefined MySQL error code meaning duplicate entry.
            if e.errno == errorcode.ER_DUP_ENTRY:
                raise ApiError(409, "EMAIL_EXISTS", "Email already registered")
            raise  # If the error is something else: We use raise to re-raise the original database error
        # retrieve the information of the patient we just inserted.
        row = fetch_patient(cursor, cursor.lastrowid)

    return jsonify(patient_json(row)), 201


# Creates a login URL that accepts POST requests.
@app.route("/api/patients/login", methods=["POST"])
def login():
    data = get_body()
    email = require_text(data, "email")
    password = data.get("password")
    if not isinstance(password, str) or not password:
        raise ApiError(400, "VALIDATION_ERROR", "password is required")

    with db_cursor() as (conn, cursor):  # Opens a database connection and creates a cursor to run SQL commands
        cursor.execute(  # Runs an SQL query to search for a patient with this email.
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s", (
                email,)
        )
        # Gets the first matching patient from the database; returns None if no patient was found.
        row = cursor.fetchone()

    # Same answer for "unknown email" and "wrong password" (do not leak which one).
    if row is None or not check_password_hash(row["password_hash"], password):
        raise ApiError(401, "INVALID_CREDENTIALS", "Wrong email or password")

    return jsonify({"patient_id": row["patient_id"], "name": row["name"]})


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    with db_cursor() as (conn, cursor):
        row = fetch_patient(cursor, patient_id)
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Patient %d not found" % patient_id)
    return jsonify(patient_json(row))


@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def add_visit(patient_id):
    """Adds 1 to completed_visits. Called by the Appointment Service only."""
    with db_cursor() as (conn, cursor):
        # One atomic UPDATE: no read-then-write race if two visits complete together.
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 WHERE patient_id = %s",
            (patient_id,),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise ApiError(404, "NOT_FOUND",
                           "Patient %d not found" % patient_id)
        # Gets the updated patient's information from the database and stores it in row.
        row = fetch_patient(cursor, patient_id)
    # Converts the patient's information into JSON and sends it back as the response.
    return jsonify(patient_json(row))


def fetch_appointments(patient_id):
    """Ask the Appointment Service for this patient's appointments (newest first)."""
    try:
        resp = requests.get(
            "%s/api/appointments" % config.APPOINTMENT_URL,
            params={"patient_id": patient_id},
            timeout=config.REQUEST_TIMEOUT,
        )
        body = resp.json() if resp.status_code == 200 else None
    except (requests.exceptions.RequestException, ValueError):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Appointment service is unavailable")
    if not isinstance(body, dict) or not isinstance(body.get("appointments"), list):
        raise ApiError(503, "SERVICE_UNAVAILABLE",
                       "Appointment service returned an error")
    return body["appointments"]


@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_appointments(patient_id):
    with db_cursor() as (conn, cursor):
        row = fetch_patient(cursor, patient_id)
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Patient %d not found" % patient_id)
    result = patient_json(row)
    result["appointments"] = fetch_appointments(patient_id)
    return jsonify(result)


# Checks whether this Python file is being run directly, rather than imported by another file.
if __name__ == "__main__":

    app.run(  # Starts the Flask server so it can receive HTTP requests.
        # Allows the server to accept requests from other devices and services, not just this computer.
        host="0.0.0.0",
        # Specifies the port number on which the Patient Service will run, taken from the configuration file.
        port=config.PORT,
        # : Flask doesn't expose those development debugging tools.
        debug=False,
        # Allows the server to handle multiple requests at the same time using threads.
        threaded=True
    )
