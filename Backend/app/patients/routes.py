from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from marshmallow import ValidationError

from app.appointments.service import linked_doctors_for_patient
from app.errors import api_error
from app.patients.links import (
    PatientLinkError,
    confirm_dependent_link,
    create_dependent,
    get_viewable_patient_profile,
    list_dependents,
    list_parents,
    request_dependent_link,
    revoke_as_dependent,
    revoke_as_manager,
)
from app.patients.schemas import (
    ConfirmDependentLinkSchema,
    CreateDependentSchema,
    LinkDependentSchema,
)
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

patients_bp = Blueprint("patients", __name__)


def _require_json() -> dict:
    if not request.is_json:
        raise PatientLinkError("validation_error", "Request body must be JSON.", 422)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise PatientLinkError("validation_error", "Request body must be JSON.", 422)
    return data


def _handle(action):
    try:
        body, status = action()
    except PatientLinkError as exc:
        return api_error(exc.code, exc.message, exc.status, exc.details)
    except ValidationError as exc:
        return api_error(
            "validation_error", "Request validation failed.", 422, exc.messages
        )
    return jsonify(body), status


@patients_bp.get("/me/doctors")
@role_required("patient")
def my_doctors():
    """
    Linked doctors from future scheduled appointments
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated linked doctors
        schema:
          $ref: '#/definitions/PaginatedDoctorList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        linked_doctors_for_patient(get_jwt_identity(), page=page, page_size=page_size)
    )


@patients_bp.post("/me/dependents")
@role_required("patient")
def create_my_dependent():
    """
    Create a new dependent patient under me
    Creates a patient account and an active manager→dependent link immediately.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/CreateDependentRequest'
    responses:
      201:
        description: Dependent created with active link
        schema:
          $ref: '#/definitions/DependentCreatedResponse'
      409:
        description: Email or phone already exists
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_create_dependent)


@patients_bp.get("/me/dependents")
@role_required("patient")
def list_my_dependents():
    """
    List my active dependents
    Returns dependent profile fields plus relationship. id is the link id for revoke.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated dependents
        schema:
          $ref: '#/definitions/PaginatedDependentList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        list_dependents(get_jwt_identity(), page=page, page_size=page_size)
    )


@patients_bp.delete("/me/dependents/<link_id>")
@role_required("patient")
def revoke_my_dependent(link_id):
    """
    Revoke a dependent link (as manager)
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: path
        name: link_id
        type: string
        required: true
    responses:
      200:
        description: Link revoked
      404:
        description: Link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: (revoke_as_manager(get_jwt_identity(), link_id), 200))


@patients_bp.post("/me/dependent-links")
@role_required("patient")
def start_dependent_link():
    """
    Start linking an existing patient by email
    Sends an OTP to the dependent. Errors clearly if the email is not found.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/LinkDependentRequest'
    responses:
      200:
        description: OTP sent
        schema:
          $ref: '#/definitions/LinkDependentResponse'
      404:
        description: Email not found
        schema:
          $ref: '#/definitions/Error'
      409:
        description: Duplicate open link
        schema:
          $ref: '#/definitions/Error'
      422:
        description: Validation failed
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_start_link)


@patients_bp.post("/me/dependent-links/confirm")
@role_required("patient")
def confirm_my_dependent_link():
    """
    Confirm a pending dependent link with OTP
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/ConfirmDependentLinkRequest'
    responses:
      200:
        description: Link activated
        schema:
          $ref: '#/definitions/DependentCreatedResponse'
      401:
        description: Invalid OTP
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Pending link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(_confirm_link)


@patients_bp.get("/me/parents")
@role_required("patient")
def list_my_parents():
    """
    List who linked me (managers/parents)
    Returns name and relationship only.
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
      - in: query
        name: page_size
        type: integer
    responses:
      200:
        description: Paginated parents
        schema:
          $ref: '#/definitions/PaginatedParentList'
    """
    page, page_size = parse_pagination_args()
    return jsonify(list_parents(get_jwt_identity(), page=page, page_size=page_size))


@patients_bp.delete("/me/parents/<link_id>")
@role_required("patient")
def revoke_my_parent(link_id):
    """
    Revoke a parent link (as dependent)
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: path
        name: link_id
        type: string
        required: true
    responses:
      200:
        description: Link revoked
      404:
        description: Link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: (revoke_as_dependent(get_jwt_identity(), link_id), 200))


@patients_bp.get("/<patient_id>/profile")
@role_required("patient")
def patient_profile(patient_id):
    """
    View a patient profile if self or manager of that patient
    ---
    tags:
      - Patients
    security:
      - Bearer: []
    parameters:
      - in: path
        name: patient_id
        type: string
        required: true
    responses:
      200:
        description: Full patient profile
        schema:
          $ref: '#/definitions/PatientProfileResponse'
      403:
        description: Not allowed
        schema:
          $ref: '#/definitions/Error'
      404:
        description: Not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(
        lambda: (get_viewable_patient_profile(get_jwt_identity(), patient_id), 200)
    )


def _create_dependent():
    data = _require_json()
    try:
        payload = CreateDependentSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return create_dependent(get_jwt_identity(), payload), 201


def _start_link():
    data = _require_json()
    try:
        payload = LinkDependentSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return (
        request_dependent_link(
            get_jwt_identity(),
            email=payload["email"],
            relationship=payload["relationship"],
        ),
        200,
    )


def _confirm_link():
    data = _require_json()
    try:
        payload = ConfirmDependentLinkSchema().load(data)
    except ValidationError as exc:
        raise PatientLinkError(
            "validation_error", "Request validation failed.", 422, exc.messages
        ) from exc
    return (
        confirm_dependent_link(
            get_jwt_identity(),
            otp=payload["otp"],
            email=payload.get("email"),
            link_id=payload.get("link_id"),
        ),
        200,
    )
