from datetime import date

import pytest

from app import create_app
from app.auth.service import create_user
from app.extensions import db
from app.models.user import User
from app.security.passwords import hash_password
from tests.auth_helpers import otp_login


PATIENT = {
    "name": "Ada Lovelace",
    "gender": "female",
    "date_of_birth": "10/12/1998",
    "phone_number": "+919876543210",
    "email": "ada@example.com",
    "role": "patient",
}

CAREGIVER_CREATE = {
    "name": "Charles Babbage",
    "gender": "male",
    "date_of_birth": "26/12/1975",
    "phone_number": "+919876543220",
    "email": "charles@example.com",
    "relationship": "father",
}


@pytest.fixture
def app(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret")
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        admin = User(
            role="admin",
            name="Admin",
            email="admin@example.com",
            password_hash=hash_password("AdminPass1"),
            is_active=True,
        )
        db.session.add(admin)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _signup(client, payload):
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _login(client, email):
    return otp_login(client, client.application, email)


def _user_id(app, email: str) -> str:
    with app.app_context():
        return User.query.filter_by(email=email).first().id


def _create_caregiver_account(app, **overrides):
    payload = {
        "role": "caregiver",
        "name": "Alan Turing",
        "email": "alan@example.com",
        "gender": "male",
        "date_of_birth": date(1972, 6, 23),
        "phone_number": "+919876543211",
    }
    payload.update(overrides)
    with app.app_context():
        return create_user(**payload)


def _outbox_otp(app) -> str:
    with app.app_context():
        outbox = app.extensions["outbox"]
        assert outbox
        return outbox[-1]["otp"]


def test_create_caregiver_and_otp_login(app, client):
    patient = _signup(client, PATIENT)
    response = client.post(
        "/api/patients/me/caregiver",
        json=CAREGIVER_CREATE,
        headers=_auth(patient["access_token"]),
    )
    assert response.status_code == 201, response.get_json()
    body = response.get_json()
    assert body["email"] == "charles@example.com"
    assert body["status"] == "active"
    assert body["relationship"] == "father"
    assert body["user_id"]
    assert "password" not in body

    mine = client.get(
        "/api/patients/me/caregiver", headers=_auth(patient["access_token"])
    )
    assert mine.status_code == 200
    caregiver = mine.get_json()["caregiver"]
    assert caregiver["email"] == "charles@example.com"
    assert caregiver["id"] == body["id"]

    login = _login(client, "charles@example.com")
    assert login["user"]["role"] == "caregiver"
    assert login["user"]["name"] == "Charles Babbage"

    patients = client.get(
        "/api/caregivers/me/patients", headers=_auth(login["access_token"])
    )
    assert patients.status_code == 200
    items = patients.get_json()["items"]
    assert len(items) == 1
    assert items[0]["email"] == "ada@example.com"
    assert items[0]["relationship"] == "father"
    assert items[0]["user_id"] == _user_id(app, "ada@example.com")


def test_one_caregiver_per_patient(app, client):
    patient = _signup(client, PATIENT)
    first = client.post(
        "/api/patients/me/caregiver",
        json=CAREGIVER_CREATE,
        headers=_auth(patient["access_token"]),
    )
    assert first.status_code == 201
    second = client.post(
        "/api/patients/me/caregiver",
        json={
            **CAREGIVER_CREATE,
            "email": "other@example.com",
            "phone_number": "+919876543221",
        },
        headers=_auth(patient["access_token"]),
    )
    assert second.status_code == 409
    assert "already has a caregiver" in second.get_json()["error"]["message"].lower()


def test_link_existing_caregiver_with_otp(app, client):
    patient = _signup(client, PATIENT)
    _create_caregiver_account(app)

    start = client.post(
        "/api/patients/me/caregiver-links",
        json={"email": "alan@example.com", "relationship": "father"},
        headers=_auth(patient["access_token"]),
    )
    assert start.status_code == 200, start.get_json()
    started = start.get_json()
    assert started["status"] == "pending"
    assert started["email"] == "alan@example.com"

    otp = _outbox_otp(app)
    confirm = client.post(
        "/api/patients/me/caregiver-links/confirm",
        json={"email": "alan@example.com", "otp": otp},
        headers=_auth(patient["access_token"]),
    )
    assert confirm.status_code == 200, confirm.get_json()
    body = confirm.get_json()
    assert body["status"] == "active"
    assert body["email"] == "alan@example.com"

    caregiver = _login(client, "alan@example.com")
    profile = client.get(
        f"/api/patients/{_user_id(app, 'ada@example.com')}/profile",
        headers=_auth(caregiver["access_token"]),
    )
    assert profile.status_code == 200
    assert profile.get_json()["patient"]["email"] == "ada@example.com"
    assert profile.get_json()["patient"]["relationship"] == "father"


def test_link_patient_email_rejected(client):
    patient = _signup(client, PATIENT)
    _signup(
        client,
        {
            **PATIENT,
            "name": "Other",
            "email": "other@example.com",
            "phone_number": "+919876543299",
        },
    )
    response = client.post(
        "/api/patients/me/caregiver-links",
        json={"email": "other@example.com", "relationship": "spouse"},
        headers=_auth(patient["access_token"]),
    )
    assert response.status_code == 422
    assert "not a caregiver" in response.get_json()["error"]["message"].lower()


def test_link_missing_email_errors(client):
    patient = _signup(client, PATIENT)
    response = client.post(
        "/api/patients/me/caregiver-links",
        json={"email": "missing@example.com", "relationship": "spouse"},
        headers=_auth(patient["access_token"]),
    )
    assert response.status_code == 404
    assert "no caregiver account found" in response.get_json()["error"]["message"].lower()


def test_link_otp_hidden_outside_debug(app, client):
    patient = _signup(client, PATIENT)
    _create_caregiver_account(app)
    headers = _auth(patient["access_token"])

    app.debug = False
    hidden = client.post(
        "/api/patients/me/caregiver-links",
        json={"email": "alan@example.com", "relationship": "father"},
        headers=headers,
    )
    assert hidden.status_code == 200
    assert "otp" not in hidden.get_json()


def test_revoke_from_both_sides(app, client):
    patient = _signup(client, PATIENT)
    created = client.post(
        "/api/patients/me/caregiver",
        json=CAREGIVER_CREATE,
        headers=_auth(patient["access_token"]),
    )
    assert created.status_code == 201

    revoke = client.delete(
        "/api/patients/me/caregiver",
        headers=_auth(patient["access_token"]),
    )
    assert revoke.status_code == 200
    assert revoke.get_json()["status"] == "revoked"

    empty = client.get(
        "/api/patients/me/caregiver", headers=_auth(patient["access_token"])
    )
    assert empty.get_json()["caregiver"] is None

    _create_caregiver_account(
        app,
        email="grace@example.com",
        phone_number="+919876543221",
        name="Grace Hopper",
    )
    start = client.post(
        "/api/patients/me/caregiver-links",
        json={"email": "grace@example.com", "relationship": "mother"},
        headers=_auth(patient["access_token"]),
    )
    assert start.status_code == 200
    otp = _outbox_otp(app)
    confirm = client.post(
        "/api/patients/me/caregiver-links/confirm",
        json={"email": "grace@example.com", "otp": otp},
        headers=_auth(patient["access_token"]),
    )
    assert confirm.status_code == 200
    link_id = confirm.get_json()["id"]

    caregiver = _login(client, "grace@example.com")
    revoke2 = client.delete(
        f"/api/caregivers/me/patients/{link_id}",
        headers=_auth(caregiver["access_token"]),
    )
    assert revoke2.status_code == 200
    assert revoke2.get_json()["status"] == "revoked"


def test_admin_list_and_revoke(app, client):
    patient = _signup(client, PATIENT)
    created = client.post(
        "/api/patients/me/caregiver",
        json=CAREGIVER_CREATE,
        headers=_auth(patient["access_token"]),
    ).get_json()

    admin = _login(client, "admin@example.com")
    listed = client.get(
        "/api/admin/patient-links", headers=_auth(admin["access_token"])
    )
    assert listed.status_code == 200
    assert listed.get_json()["total"] >= 1
    item = listed.get_json()["items"][0]
    assert set(item.keys()) == {
        "id",
        "relationship",
        "status",
        "caregiver_name",
        "patient_name",
    }

    revoked = client.delete(
        f"/api/admin/patient-links/{created['id']}",
        headers=_auth(admin["access_token"]),
    )
    assert revoked.status_code == 200
    assert revoked.get_json()["status"] == "revoked"


def test_old_dependent_routes_removed(client):
    patient = _signup(client, PATIENT)
    headers = _auth(patient["access_token"])
    assert client.post("/api/patients/me/dependents", json={}, headers=headers).status_code == 404
    assert client.get("/api/patients/me/parents", headers=headers).status_code == 404
