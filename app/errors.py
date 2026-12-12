from flask import jsonify
from flask_limiter.errors import RateLimitExceeded

GENERIC_VALIDATION_MESSAGE = "Request validation failed."


def _first_message(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        for item in value:
            found = _first_message(item)
            if found:
                return found
    if isinstance(value, dict):
        for item in value.values():
            found = _first_message(item)
            if found:
                return found
    return None


def api_error(code: str, message: str, status: int, details: dict | None = None):
    if code == "validation_error" and details and message == GENERIC_VALIDATION_MESSAGE:
        message = _first_message(details) or message
    return jsonify(
        {"error": {"code": code, "message": message, "details": details or {}}}
    ), status


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_error):
        return api_error("not_found", "Resource not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return api_error("method_not_allowed", "Method not allowed.", 405)

    @app.errorhandler(413)
    def request_too_large(_error):
        return api_error("validation_error", "Request body is too large.", 413)

    @app.errorhandler(429)
    def rate_limited(_error):
        return api_error("rate_limit", "Too many requests. Try again later.", 429)

    @app.errorhandler(RateLimitExceeded)
    def limiter_rate_limited(_error):
        return api_error("rate_limit", "Too many requests. Try again later.", 429)
