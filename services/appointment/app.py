from flask import Flask, jsonify
import config


def error_response(status_code: int, code: str, message: str):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


app = Flask(__name__)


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


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=config.PORT,
        debug=True
    )
