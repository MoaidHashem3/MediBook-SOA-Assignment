from flask import Flask, jsonify, request
import mysql.connector
import config
from booking import booking_bp          #AS

from appointment_repository import (
    get_appointment_by_id,
    get_appointments_by_patient
)


def error_response(status_code: int, code: str, message: str):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


app = Flask(__name__)
app.register_blueprint(booking_bp)      # AS


def parse_positive_id(value):
    try:
        parsed = int(value)
        if parsed <= 0:
            return None
        return parsed
    except (ValueError, TypeError):
        return None


def serialize_appointment(appointment):
    if appointment is None:
        return None

    result = dict(appointment)

    for field in ("created_at", "updated_at"):
        if result.get(field) is not None:
            result[field] = result[field].isoformat(sep=" ")

    return result


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "appointment",
        "status": "UP"
    }), 200


@app.errorhandler(404)
def not_found(error):
    return error_response(404, "NOT_FOUND", "The requested endpoint was not found")


@app.errorhandler(405)
def method_not_allowed(error):
    return error_response(405, "METHOD_NOT_ALLOWED", "The HTTP method is not allowed for this endpoint")


@app.errorhandler(500)
def internal_server_error(error):
    return error_response(500, "INTERNAL_SERVER_ERROR", "An unexpected server error occurred")


@app.route("/api/appointments/<appointment_id>", methods=["GET"])
def get_appointment(appointment_id):

    appointment_id = parse_positive_id(appointment_id)

    if appointment_id is None:
        return error_response(
            400,
            "VALIDATION_ERROR",
            "appointment_id must be a positive integer"
        )

    try:
        appointment = get_appointment_by_id(appointment_id)

        if appointment is None:
            return error_response(
                404,
                "NOT_FOUND",
                "Appointment not found"
            )

        return jsonify(serialize_appointment(appointment)), 200

    except mysql.connector.Error:
        app.logger.exception("Database error while retrieving appointment")
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Appointment database is temporarily unavailable"
        )


@app.route("/api/appointments", methods=["GET"])
def get_patient_appointments():

    patient_id = request.args.get("patient_id")

    if patient_id is None:
        return error_response(
            400,
            "VALIDATION_ERROR",
            "patient_id is required"
        )

    patient_id = parse_positive_id(patient_id)

    if patient_id is None:
        return error_response(
            400,
            "VALIDATION_ERROR",
            "patient_id must be a positive integer"
        )

    try:
        appointments = get_appointments_by_patient(patient_id)

        result = [
            serialize_appointment(appointment)
            for appointment in appointments
        ]

        return jsonify({"appointments": result}), 200

    except mysql.connector.Error:
        app.logger.exception(
            "Database error while retrieving patient appointments")
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Appointment database is temporarily unavailable"
        )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=config.PORT,
        debug=True
    )
