
from flask import Flask, jsonify
from db import get_db_connection
import mysql.connector

app = Flask(__name__)


# Health Check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "billing",
        "status": "UP"
    }), 200


# Get Insurance Plan
@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_insurance_plan(plan_code):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT plan_code, plan_name, coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
        """

        cursor.execute(query, (plan_code,))
        plan = cursor.fetchone()

        if plan is None:
            return jsonify({
                "error": {
                    "code": "NOT_FOUND",
                    "message": "Insurance plan not found."
                }
            }), 404

        return jsonify(plan), 200

    except mysql.connector.Error:
        return jsonify({
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": "Billing database is currently unavailable."
            }
        }), 503

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# 404 Error Handler
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": {
            "code": "NOT_FOUND",
            "message": "The requested resource was not found."
        }
    }), 404


# 500 Error Handler
@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred."
        }
    }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)
