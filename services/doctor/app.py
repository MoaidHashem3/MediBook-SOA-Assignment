from flask import Flask, jsonify, request
import mysql.connector
from datetime import datetime, date, time, timedelta
from werkzeug.exceptions import HTTPException
from decimal import Decimal
import config

app = Flask(__name__)


def format_value(value):
    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, time):
        return value.strftime("%H:%M")

    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"

    return value


def format_row(row):
    return {key: format_value(value) for key, value in row.items()}


def error_response(code, message, status):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


#health
@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        if error.code == 404:
            return error_response("NOT_FOUND", "The requested endpoint was not found", 404)
        if error.code == 405:
            return error_response("METHOD_NOT_ALLOWED", "The HTTP method is not allowed", 405)
        if error.code < 500:
            return error_response("HTTP_ERROR", error.description, error.code)
    app.logger.exception("Unexpected Doctor Service error")
    return error_response("INTERNAL_SERVER_ERROR", "An unexpected server error occurred", 500)

@app.route("/health", methods=["GET"])
def health(): #Patient Service is running?
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}) #jsonify(): converts a Python dictionary into a JSON HTTP response

#get all doctors
@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    specialty = request.args.get("specialty")

    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG) #Open the database connection
        cursor = conn.cursor(dictionary=True)

        if specialty:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                WHERE specialty = %s
                """,
                (specialty,)
            )
        else:
            cursor.execute(
                """
                SELECT doctor_id, name, specialty, consultation_fee, room
                FROM doctors
                """
            )

        doctors = cursor.fetchall()

        return jsonify([format_row(doctor) for doctor in doctors]), 200

    except Exception:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not retrieve doctors",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


#get doctor by ID
@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG)
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT doctor_id, name, specialty, consultation_fee, room
            FROM doctors
            WHERE doctor_id = %s
            """,
            (doctor_id,)
        )

        doctor = cursor.fetchone()

        if not doctor:
            return error_response(
                "NOT_FOUND",
                "Doctor not found",
                404
            )

        return jsonify(format_row(doctor)), 200

    except Exception:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not retrieve doctor",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


#get available slots
@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):
    requested_date = request.args.get("date")

    if requested_date:
        try:
            if datetime.strptime(requested_date, "%Y-%m-%d").date().isoformat() != requested_date:
                raise ValueError("Non-canonical date")
        except ValueError:
            return error_response(
                "VALIDATION_ERROR",
                "Date must use YYYY-MM-DD format",
                400
            )

    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG) #Open the database connection
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT doctor_id FROM doctors WHERE doctor_id = %s",
            (doctor_id,)
        )

        if not cursor.fetchone():
            return error_response(
                "NOT_FOUND",
                "Doctor not found",
                404
            )

        query = """
            SELECT slot_id, doctor_id, slot_date, start_time, status
            FROM slots
            WHERE doctor_id = %s AND status = 'AVAILABLE'
        """

        params = [doctor_id]

        if requested_date:
            query += " AND slot_date = %s"
            params.append(requested_date)

        query += " ORDER BY slot_date, start_time"

        cursor.execute(query, tuple(params))
        slots = cursor.fetchall()

        return jsonify([format_row(slot) for slot in slots]), 200

    except Exception:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not retrieve slots",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


#get one slot by ID
@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG)
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT slot_id, doctor_id, slot_date, start_time, status
            FROM slots
            WHERE slot_id = %s
            """,
            (slot_id,)
        )

        slot = cursor.fetchone()

        if not slot:
            return error_response(
                "NOT_FOUND",
                "Slot not found",
                404
            )

        return jsonify(format_row(slot)), 200

    except Exception:
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not retrieve slot",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


#reserve a slot
@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG) #Open the database connection
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s AND status = 'AVAILABLE'
            """,
            (slot_id,)
        )

        if cursor.rowcount == 0:
            conn.rollback()

            cursor.execute(
                "SELECT slot_id FROM slots WHERE slot_id = %s",
                (slot_id,)
            )

            if not cursor.fetchone():
                return error_response(
                    "NOT_FOUND",
                    "Slot not found",
                    404
                )

            return error_response(
                "SLOT_NOT_AVAILABLE",
                "This slot is already booked",
                409
            )

        conn.commit()

        return jsonify({
            "message": "Slot reserved successfully",
            "slot_id": slot_id,
            "status": "BOOKED"
        }), 200

    except Exception:
        if conn:
            conn.rollback()

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not reserve slot",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


#release a booked slot
@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**config.DB_CONFIG) #Open the database connection
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s AND status = 'BOOKED'
            """,
            (slot_id,)
        )

        if cursor.rowcount == 0:
            conn.rollback()

            cursor.execute(
                "SELECT status FROM slots WHERE slot_id = %s",
                (slot_id,)
            )

            slot = cursor.fetchone()

            if not slot:
                return error_response(
                    "NOT_FOUND",
                    "Slot not found",
                    404
                )

            return error_response(
                "INVALID_STATUS",
                "Only booked slots can be released",
                409
            )

        conn.commit()

        return jsonify({
            "message": "Slot released successfully",
            "slot_id": slot_id,
            "status": "AVAILABLE"
        }), 200

    except Exception:
        if conn:
            conn.rollback()

        return error_response(
            "SERVICE_UNAVAILABLE",
            "Could not release slot",
            503
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=False)
