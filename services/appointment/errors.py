from flask import jsonify


def error_response(status_code: int, code: str, message: str):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code
