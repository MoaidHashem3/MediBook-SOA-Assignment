
from flask import Flask, jsonify, request
from decimal import Decimal
import mysql.connector
from werkzeug.exceptions import HTTPException
from db import get_db_connection
from billing_logic import calculate_billing, BillingError


app = Flask(__name__)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def json_safe(data):
    """Convert database and billing values into JSON-compatible values."""

    if isinstance(data, dict):
        return {
            key: json_safe(value)
            for key, value in data.items()
        }

    if isinstance(data, list):
        return [json_safe(value) for value in data]

    if isinstance(data, Decimal):
        return float(data)

    if hasattr(data, "isoformat"):
        return data.isoformat()

    return data


def close_database(cursor, connection):
    """Safely close database resources."""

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


def rollback_database(connection):
    """Safely roll back a database transaction."""

    if connection is not None:
        try:
            connection.rollback()
        except Exception:
            pass


def error_response(code, message, status):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "billing",
        "status": "UP"
    }), 200


# ==========================================
# GET INSURANCE PLAN
# ==========================================

@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_insurance_plan_details(plan_code):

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

        plan = cursor.fetchone()

        if plan is None:
            return error_response(
                "NOT_FOUND",
                "Insurance plan not found.",
                404
            )

        return jsonify(json_safe(plan)), 200

    except mysql.connector.Error:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Billing database is currently unavailable.",
            503
        )

    finally:
        close_database(cursor, connection)


# ==========================================
# PHASE 2: CALCULATE BILLING QUOTE
# ==========================================

@app.route("/api/billing/quote", methods=["POST"])
def create_quote():

    try:
        # 1. Receive JSON request
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return error_response(
                "VALIDATION_ERROR",
                "A JSON request body is required.",
                400
            )

        # 2. Get required IDs
        patient_id = data.get("patient_id")
        doctor_id = data.get("doctor_id")

        if patient_id is None or doctor_id is None:
            return error_response(
                "VALIDATION_ERROR",
                "patient_id and doctor_id are required.",
                400
            )

        # 3. Validate IDs
        if (
            isinstance(patient_id, bool)
            or isinstance(doctor_id, bool)
            or not isinstance(patient_id, int)
            or not isinstance(doctor_id, int)
            or patient_id <= 0
            or doctor_id <= 0
        ):
            return error_response(
                "VALIDATION_ERROR",
                "patient_id and doctor_id must be positive integers.",
                400
            )

        # 4. Calculate using shared billing logic
        quote = calculate_billing(patient_id, doctor_id)

        # 5. Return quote without saving an invoice
        return jsonify(json_safe(quote)), 200

    except BillingError as error:
        return error_response(
            error.code,
            error.message,
            error.status
        )


# ==========================================
# PHASE 2: CREATE AND SAVE INVOICE
# ==========================================

@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():

    connection = None
    cursor = None

    try:
        # 1. Receive JSON request
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return error_response(
                "VALIDATION_ERROR",
                "A JSON request body is required.",
                400
            )

        # 2. Get required IDs
        appointment_id = data.get("appointment_id")
        patient_id = data.get("patient_id")
        doctor_id = data.get("doctor_id")

        if any(
            value is None
            for value in [appointment_id, patient_id, doctor_id]
        ):
            return error_response(
                "VALIDATION_ERROR",
                "appointment_id, patient_id and doctor_id are required.",
                400
            )

        # 3. Validate IDs
        ids = [appointment_id, patient_id, doctor_id]

        if any(
            isinstance(value, bool)
            or not isinstance(value, int)
            or value <= 0
            for value in ids
        ):
            return error_response(
                "VALIDATION_ERROR",
                "All IDs must be positive integers.",
                400
            )

        # 4. Connect to Billing database
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # 5. Check for an existing invoice
        cursor.execute(
            """
            SELECT invoice_id
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,)
        )

        existing_invoice = cursor.fetchone()

        if existing_invoice:
            return error_response(
                "INVOICE_ALREADY_EXISTS",
                "An invoice already exists for this appointment.",
                409
            )

        # 6. Calculate using the SAME function as the quote endpoint
        billing = calculate_billing(patient_id, doctor_id)

        # 7. Insert invoice
        cursor.execute(
            """
            INSERT INTO invoices (
                appointment_id,
                patient_id,
                consultation_fee,
                loyalty_discount,
                insurance_covered,
                booking_fee,
                total
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                appointment_id,
                patient_id,
                billing["consultation_fee"],
                billing["loyalty_discount"],
                billing["insurance_covered"],
                billing["booking_fee"],
                billing["total"]
            )
        )

        # 8. Save changes
        connection.commit()

        # 9. Retrieve the newly created invoice
        invoice_id = cursor.lastrowid

        cursor.execute(
            """
            SELECT *
            FROM invoices
            WHERE invoice_id = %s
            """,
            (invoice_id,)
        )

        invoice = cursor.fetchone()

        if invoice is None:
            return error_response(
                "INVOICE_RETRIEVAL_ERROR",
                "Invoice was saved but could not be retrieved.",
                500
            )
      
        # 10. Return saved invoice
        return jsonify(json_safe(invoice)), 201

    except BillingError as error:
        rollback_database(connection)

        app.logger.exception(
            "Billing calculation failed during invoice creation: %s",
            error
        )

        return error_response(
            error.code,
            error.message,
            error.status
        )

    except mysql.connector.IntegrityError as error:
        rollback_database(connection)

        app.logger.exception(
            "Invoice integrity error: %s",
            error
        )

        return error_response(
            "INVOICE_ALREADY_EXISTS",
            "An invoice already exists or violates a database constraint.",
            409
        )

    except mysql.connector.Error as error:
        rollback_database(connection)

        app.logger.exception(
            "Invoice creation database error: %s",
            error
        )

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Billing database is unavailable.",
            503
        )

    except Exception as error:
        rollback_database(connection)

        app.logger.exception(
            "Unexpected invoice creation error: %s",
            error
        )

        return error_response(
            "INTERNAL_SERVER_ERROR",
            "An unexpected error occurred during invoice creation.",
            500
        )

    finally:
        close_database(cursor, connection)



# ==========================================
# PHASE 2: CANCEL INVOICE
# ==========================================

@app.route(
    "/api/billing/invoices/<int:appointment_id>/cancel",
    methods=["PUT"]
)
def cancel_invoice(appointment_id):

    connection = None
    cursor = None

    try:
        # 1. Validate appointment ID
        if appointment_id <= 0:
            return error_response(
                "VALIDATION_ERROR",
                "appointment_id must be a positive integer.",
                400
            )

        # 2. Connect to Billing database
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # 3. Find the invoice
        cursor.execute(
            """
            SELECT invoice_id, status
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,)
        )

        invoice = cursor.fetchone()

        # 4. Check whether invoice exists
        if invoice is None:
            return error_response(
                "NOT_FOUND",
                "Invoice not found for this appointment.",
                404
            )

        # 5. If already cancelled, report a conflict (assignment: 404, 409)
        if invoice["status"] == "CANCELLED":
            return error_response(
                "INVALID_STATUS",
                "Invoice for this appointment is already cancelled.",
                409
            )
        # 6. Update invoice status
        cursor.execute(
            """
            UPDATE invoices
            SET status = 'CANCELLED'
            WHERE appointment_id = %s AND status = 'ISSUED'
            """,
            (appointment_id,)
        )

        if cursor.rowcount == 0:
            return error_response(
                "INVALID_STATUS",
                "Invoice for this appointment is already cancelled.",
                409
            )

        # 7. Save changes
        connection.commit()

        # 8. Return success
        return jsonify({
            "message": "Invoice cancelled successfully.",
            "appointment_id": appointment_id,
            "status": "CANCELLED"
        }), 200

    except mysql.connector.Error as error:
        rollback_database(connection)

        app.logger.exception(
            "Invoice cancellation database error: %s",
            error
        )

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Billing database is unavailable.",
            503
        )

    except Exception as error:
        rollback_database(connection)

        app.logger.exception(
            "Unexpected invoice cancellation error: %s",
            error
        )

        return error_response(
            "INTERNAL_SERVER_ERROR",
            "An unexpected error occurred during invoice cancellation.",
            500
        )

    finally:
        close_database(cursor, connection)


# ==========================================
# PHASE 2: GET INVOICE BY APPOINTMENT ID
# ==========================================

@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):

    connection = None
    cursor = None

    try:
        # 1. Validate appointment ID
        if appointment_id <= 0:
            return error_response(
                "VALIDATION_ERROR",
                "appointment_id must be a positive integer.",
                400
            )

        # 2. Connect to Billing database
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # 3. Search for invoice
        cursor.execute(
            """
            SELECT *
            FROM invoices
            WHERE appointment_id = %s
            """,
            (appointment_id,)
        )

        invoice = cursor.fetchone()

        # 4. Check whether invoice exists
        if invoice is None:
            return error_response(
                "NOT_FOUND",
                "Invoice not found for this appointment.",
                404
            )

        # 5. Return invoice
        return jsonify(json_safe(invoice)), 200

    except mysql.connector.Error:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Billing database is unavailable.",
            503
        )

    finally:
        close_database(cursor, connection)


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(404)
def not_found(error):
    return error_response(
        "NOT_FOUND",
        "The requested resource was not found.",
        404
    )


@app.errorhandler(500)
def internal_error(error):
    return error_response(
        "INTERNAL_SERVER_ERROR",
        "An unexpected server error occurred.",
        500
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
    """Safety net: any error becomes JSON, never an HTML page."""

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

# ==========================================
# RUN BILLING SERVICE
# ==========================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5003,
        debug=False
    )
