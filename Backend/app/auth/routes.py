from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from marshmallow import ValidationError

from app.auth.schemas import (
    ChangePasswordSchema,
    ForgotPasswordSchema,
    LoginOtpRequestSchema,
    LoginSchema,
    ProfileUpdateSchema,
    RefreshSchema,
    ResetPasswordSchema,
    SignupSchema,
)
from app.auth.service import (
    AuthError,
    change_password,
    create_user,
    login_with_otp,
    logout,
    request_login_otp,
    send_signup_otp,
    reset_password_with_otp,
    rotate_refresh_token,
    update_profile,
)
from app.errors import api_error
from app.extensions import db, limiter
from app.models.user import User

auth_bp = Blueprint("auth", __name__)


def _json_body():
    if not request.is_json:
        return None
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _validation_details(exc: AuthError) -> dict:
    cause = exc.__cause__
    if isinstance(cause, ValidationError):
        return cause.messages
    return {}


@auth_bp.post("/signup")
@limiter.limit("5 per minute")
def signup():
    """
    Register a patient
    Creates the account and emails a 6-digit verification code. No tokens yet.
    Verify with POST /api/auth/login using email + OTP. Resend with POST /api/auth/otp.
    Caregivers are created by a patient via POST /api/patients/me/caregiver.
    ---
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/SignupRequest'
    responses:
      201:
        description: Account created and verification OTP sent
        schema:
          $ref: '#/definitions/LoginOtpResponse'
      409:
        description: Email or phone already exists
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _signup())


@auth_bp.post("/otp")
@limiter.limit("5 per minute")
def request_otp():
    """
    Request a login OTP
    Emails a 6-digit code if the account exists; otherwise returns 404.
    In debug mode the success response also includes the OTP as `otp`.
    ---
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LoginOtpRequest'
    responses:
      200:
        description: OTP sent
        schema:
          $ref: '#/definitions/LoginOtpResponse'
      404:
        description: No account found for that email
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_request_otp)


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    """
    Log in or verify signup with email OTP
    After POST /api/auth/otp (or patient signup), send email + the 6-digit code.
    Patients, caregivers, doctors, and admins use this endpoint.
    ---
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LoginRequest'
    responses:
      200:
        description: Login succeeded
        schema:
          $ref: '#/definitions/AuthResponse'
      401:
        description: Invalid or expired OTP
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _login())


@auth_bp.post("/refresh")
@limiter.limit("20 per minute")
def refresh():
    """
    Rotate tokens
    Accepts a refresh token in the JSON body and returns a new access and refresh pair.
    Reusing a revoked refresh token revokes every refresh token for that user.
    ---
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/RefreshRequest'
    responses:
      200:
        description: New token pair
        schema:
          $ref: '#/definitions/AuthResponse'
      401:
        description: Refresh token rejected
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _refresh())


@auth_bp.post("/logout")
@jwt_required()
def logout_view():
    """
    Log out
    Revokes the presented refresh token and blocklists the current access token.
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LogoutRequest'
    responses:
      200:
        description: Logged out
        schema:
          $ref: '#/definitions/MessageResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _logout())


@auth_bp.get("/me")
@jwt_required()
def me():
    """
    Current user
    Returns the profile for the access token.
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    responses:
      200:
        description: Current user
        schema:
          $ref: '#/definitions/UserResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
    """
    user = db.session.get(User, get_jwt_identity())
    if user is None or not user.is_active:
        return api_error("unauthorized", "Authentication is required.", 401)
    return jsonify({"user": user.to_public()})


@auth_bp.patch("/me")
@jwt_required()
def update_me():
    """
    Edit my profile
    Patients, caregivers, and doctors can update their own name, gender, date of birth, and phone number.
    Send only the fields to change. Email and role cannot be changed here.
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ProfileUpdateRequest'
    responses:
      200:
        description: Profile updated
        schema:
          $ref: '#/definitions/UserResponse'
      401:
        description: Authentication failed
        schema:
          $ref: '#/definitions/Error'
      403:
        description: Role cannot edit profile here (admin only)
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Phone number already in use
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: _update_me())


@auth_bp.post("/change-password")
@jwt_required()
@limiter.limit("5 per minute")
def change_password_view():
    """
    Change stored password (legacy, unused for login)
    Login is email + OTP for every role. This only updates an unused password hash.
    ---
    deprecated: true
    tags:
      - Auth
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ChangePasswordRequest'
    responses:
      200:
        description: Password changed
        schema:
          $ref: '#/definitions/MessageResponse'
      401:
        description: Authentication failed or current password incorrect
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_change_password)


@auth_bp.post("/forgot-password")
@limiter.limit("5 per minute")
def forgot_password_view():
    """
    Request a login OTP (alias of POST /api/auth/otp)
    Prefer POST /api/auth/otp. Same body and response: emails a 6-digit login code.
    ---
    deprecated: true
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LoginOtpRequest'
    responses:
      200:
        description: OTP sent
        schema:
          $ref: '#/definitions/LoginOtpResponse'
      404:
        description: No account found for that email
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_forgot_password)


@auth_bp.post("/reset-password")
@limiter.limit("5 per minute")
def reset_password_view():
    """
    Reset stored password (legacy, unused for login)
    Login is email + OTP for every role. This only updates an unused password hash.
    ---
    deprecated: true
    tags:
      - Auth
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ResetPasswordRequest'
    responses:
      200:
        description: Password reset
        schema:
          $ref: '#/definitions/MessageResponse'
      401:
        description: Invalid or expired OTP
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_reset_password)


def _signup():
    data = _require_json()
    try:
        payload = SignupSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    user = create_user(
        role=payload["role"],
        name=payload["name"],
        email=payload["email"],
        gender=payload["gender"],
        date_of_birth=payload["date_of_birth"],
        phone_number=payload["phone_number"],
    )
    return send_signup_otp(user), 201


def _request_otp():
    data = _require_json()
    try:
        payload = LoginOtpRequestSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    return request_login_otp(payload["email"]), 200


def _login():
    data = _require_json()
    try:
        payload = LoginSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    return login_with_otp(payload["email"], payload["otp"]), 200


def _refresh():
    data = _require_json()
    try:
        payload = RefreshSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    return rotate_refresh_token(payload["refresh_token"]), 200


def _logout():
    data = _require_json()
    try:
        payload = RefreshSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    logout(get_jwt_identity(), get_jwt(), payload["refresh_token"])
    return {"message": "Logged out."}, 200


def _update_me():
    data = _require_json()
    try:
        payload = ProfileUpdateSchema().load(data)
    except ValidationError as exc:
        raise AuthError(
            "validation_error", "Request validation failed.", 422
        ) from exc
    user = update_profile(get_jwt_identity(), payload)
    return {"user": user.to_public()}, 200


def _change_password():
    data = _require_json()
    try:
        payload = ChangePasswordSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    change_password(
        get_jwt_identity(),
        payload["current_password"],
        payload["new_password"],
    )
    return {"message": "Password changed successfully."}, 200


def _forgot_password():
    data = _require_json()
    try:
        payload = ForgotPasswordSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    return request_login_otp(payload["email"]), 200


def _reset_password():
    data = _require_json()
    try:
        payload = ResetPasswordSchema().load(data)
    except ValidationError as exc:
        raise AuthError("validation_error", "Request validation failed.", 422) from exc
    return (
        reset_password_with_otp(
            payload["email"], payload["otp"], payload["new_password"]
        ),
        200,
    )


def _require_json():
    body = _json_body()
    if body is None:
        raise AuthError("validation_error", "Request body must be JSON.", 422)
    return body


def _handle(action):
    try:
        body, status = action()
    except AuthError as exc:
        return api_error(exc.code, exc.message, exc.status, _validation_details(exc))
    return jsonify(body), status
