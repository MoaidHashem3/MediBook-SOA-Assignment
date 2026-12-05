
from flask import Flask, jsonify
import config
from errors import error_response
from flask import jsonify

def error_response(status_code: int, code: str, message: str):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code

# ==========================================
# INITIALIZE FLASK
# ==========================================

app = Flask(__name__)


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "service": "appointment",
        "status": "UP"
    }), 200


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(404)
def not_found(error):

    return error_response(
        "NOT_FOUND",
        "The requested endpoint was not found",
        404
    )


@app.errorhandler(405)
def method_not_allowed(error):

    return error_response(
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not allowed for this endpoint",
        405
    )


@app.errorhandler(500)
def internal_server_error(error):

    return error_response(
        "INTERNAL_SERVER_ERROR",
        "An unexpected server error occurred",
        500
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=config.PORT,
        debug=True
    )
