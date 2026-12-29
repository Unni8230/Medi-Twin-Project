from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity
from marshmallow import ValidationError

from app.errors import api_error
from app.patients.links import (
    PatientLinkError,
    list_patients_for_caregiver,
    revoke_as_caregiver,
)
from app.security.decorators import role_required
from app.utils.pagination import parse_pagination_args

caregivers_bp = Blueprint("caregivers", __name__)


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


@caregivers_bp.get("/me/patients")
@role_required("caregiver")
def my_patients():
    """
    List patients I care for
    A caregiver can have many patients. Patients add the caregiver; this list is view/remove only.
    ---
    tags:
      - Caregivers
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
        description: Paginated patients
        schema:
          $ref: '#/definitions/PaginatedCaregiverPatientList'
      403:
        description: Not a caregiver
        schema:
          $ref: '#/definitions/Error'
    """
    page, page_size = parse_pagination_args()
    return jsonify(
        list_patients_for_caregiver(
            get_jwt_identity(), page=page, page_size=page_size
        )
    )


@caregivers_bp.delete("/me/patients/<link_id>")
@role_required("caregiver")
def unlink_patient(link_id):
    """
    Unlink a patient (as caregiver)
    ---
    tags:
      - Caregivers
    security:
      - Bearer: []
    parameters:
      - in: path
        name: link_id
        type: string
        required: true
        description: Link id from GET /caregivers/me/patients
    responses:
      200:
        description: Link revoked
        schema:
          $ref: '#/definitions/CaregiverLinkSummary'
      404:
        description: Link not found
        schema:
          $ref: '#/definitions/Error'
    """
    return _handle(lambda: (revoke_as_caregiver(get_jwt_identity(), link_id), 200))
