import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.passwords import hash_password


MANAGER = {
    "name": "Ada Lovelace",
    "gender": "female",
    "date_of_birth": "10/12/1998",
    "phone_number": "+919876543210",
    "email": "ada@example.com",
    "password": "SecretPass1",
    "role": "patient",
}

EXISTING = {
    "name": "Alan Turing",
    "gender": "male",
    "date_of_birth": "23/06/2012",
    "phone_number": "+919876543211",
    "email": "alan@example.com",
    "password": "SecretPass1",
    "role": "patient",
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


def _login(client, email, password="SecretPass1"):
    response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    return response.get_json()


def test_create_dependent_and_login(client):
    manager = _signup(client, MANAGER)
    response = client.post(
        "/api/patients/me/dependents",
        json={
            "name": "Charles Babbage",
            "gender": "male",
            "date_of_birth": "26/12/2015",
            "phone_number": "+919876543220",
            "email": "charles@example.com",
            "password": "SecretPass1",
            "relationship": "son",
        },
        headers=_auth(manager["access_token"]),
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["email"] == "charles@example.com"
    assert body["status"] == "active"
    assert body["relationship"] == "son"
    assert "link_id" not in body
    assert set(body.keys()) == {
        "id",
        "name",
        "email",
        "gender",
        "date_of_birth",
        "phone_number",
        "relationship",
        "status",
    }

    login = _login(client, "charles@example.com")
    assert login["user"]["name"] == "Charles Babbage"

    listed = client.get(
        "/api/patients/me/dependents", headers=_auth(manager["access_token"])
    )
    assert listed.status_code == 200
    items = listed.get_json()["items"]
    assert len(items) == 1
    assert items[0]["email"] == "charles@example.com"
    assert items[0]["relationship"] == "son"
    assert items[0]["phone_number"] == "+919876543220"
    assert items[0]["id"] == body["id"]
    assert "link_id" not in items[0]
    assert "role" not in items[0]
    assert "is_active" not in items[0]

    dependent_token = login["access_token"]
    parents = client.get(
        "/api/patients/me/parents", headers=_auth(dependent_token)
    )
    assert parents.status_code == 200
    parent_items = parents.get_json()["items"]
    assert len(parent_items) == 1
    assert parent_items[0] == {
        "id": body["id"],
        "name": "Ada Lovelace",
        "relationship": "son",
    }


def test_link_start_includes_otp_only_in_debug(app, client):
    manager = _signup(client, MANAGER)
    _signup(client, EXISTING)
    _signup(
        client,
        {**EXISTING, "name": "Grace Hopper", "email": "grace3@example.com",
         "phone_number": "+919876543299"},
    )
    headers = _auth(manager["access_token"])

    app.debug = False
    hidden = client.post(
        "/api/patients/me/dependent-links",
        json={"email": "alan@example.com", "relationship": "son"},
        headers=headers,
    )
    assert hidden.status_code == 200
    assert "otp" not in hidden.get_json()

    app.debug = True
    shown = client.post(
        "/api/patients/me/dependent-links",
        json={"email": "grace3@example.com", "relationship": "daughter"},
        headers=headers,
    )
    assert shown.status_code == 200
    with app.app_context():
        assert shown.get_json()["otp"] == app.extensions["outbox"][-1]["otp"]
    app.debug = False


def test_link_missing_email_errors(client):
    manager = _signup(client, MANAGER)
    response = client.post(
        "/api/patients/me/dependent-links",
        json={"email": "missing@example.com", "relationship": "spouse"},
        headers=_auth(manager["access_token"]),
    )
    assert response.status_code == 404
    error = response.get_json()["error"]
    assert error["code"] == "not_found"
    assert "no patient account found" in error["message"].lower()


def test_link_existing_with_otp(app, client):
    manager = _signup(client, MANAGER)
    _signup(client, EXISTING)

    start = client.post(
        "/api/patients/me/dependent-links",
        json={"email": "alan@example.com", "relationship": "son"},
        headers=_auth(manager["access_token"]),
    )
    assert start.status_code == 200
    started = start.get_json()
    assert started["status"] == "pending"
    assert started["email"] == "alan@example.com"
    assert "link" not in started

    with app.app_context():
        outbox = app.extensions["outbox"]
        assert outbox
        otp = outbox[-1]["otp"]

    confirm = client.post(
        "/api/patients/me/dependent-links/confirm",
        json={"email": "alan@example.com", "otp": otp},
        headers=_auth(manager["access_token"]),
    )
    assert confirm.status_code == 200
    body = confirm.get_json()
    assert body["status"] == "active"
    assert body["email"] == "alan@example.com"

    patient_id = _user_id(app, "alan@example.com")
    profile = client.get(
        f"/api/patients/{patient_id}/profile",
        headers=_auth(manager["access_token"]),
    )
    assert profile.status_code == 200
    patient = profile.get_json()["patient"]
    assert patient["email"] == "alan@example.com"
    assert patient["relationship"] == "son"
    assert "link_id" not in patient
    assert "role" not in patient

    dependent = _login(client, "alan@example.com")
    upward = client.get(
        f"/api/patients/{_user_id(app, 'ada@example.com')}/profile",
        headers=_auth(dependent["access_token"]),
    )
    assert upward.status_code == 403


def test_revoke_from_both_sides(client):
    manager = _signup(client, MANAGER)
    created = client.post(
        "/api/patients/me/dependents",
        json={
            "name": "Charles Babbage",
            "gender": "male",
            "date_of_birth": "26/12/2015",
            "phone_number": "+919876543220",
            "email": "charles@example.com",
            "password": "SecretPass1",
            "relationship": "son",
        },
        headers=_auth(manager["access_token"]),
    ).get_json()
    link_id = created["id"]

    revoke = client.delete(
        f"/api/patients/me/dependents/{link_id}",
        headers=_auth(manager["access_token"]),
    )
    assert revoke.status_code == 200
    assert revoke.get_json()["status"] == "revoked"
    assert revoke.get_json()["id"] == link_id

    listed = client.get(
        "/api/patients/me/dependents", headers=_auth(manager["access_token"])
    )
    assert listed.get_json()["total"] == 0

    created2 = client.post(
        "/api/patients/me/dependents",
        json={
            "name": "Grace Hopper",
            "gender": "female",
            "date_of_birth": "09/12/2014",
            "phone_number": "+919876543221",
            "email": "grace2@example.com",
            "password": "SecretPass1",
            "relationship": "daughter",
        },
        headers=_auth(manager["access_token"]),
    ).get_json()
    link_id2 = created2["id"]
    dependent = _login(client, "grace2@example.com")
    revoke2 = client.delete(
        f"/api/patients/me/parents/{link_id2}",
        headers=_auth(dependent["access_token"]),
    )
    assert revoke2.status_code == 200
    assert revoke2.get_json()["status"] == "revoked"


def test_admin_list_and_revoke(client):
    manager = _signup(client, MANAGER)
    created = client.post(
        "/api/patients/me/dependents",
        json={
            "name": "Charles Babbage",
            "gender": "male",
            "date_of_birth": "26/12/2015",
            "phone_number": "+919876543220",
            "email": "charles@example.com",
            "password": "SecretPass1",
            "relationship": "son",
        },
        headers=_auth(manager["access_token"]),
    ).get_json()

    admin = _login(client, "admin@example.com", "AdminPass1")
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
        "manager_name",
        "dependent_name",
    }

    revoked = client.delete(
        f"/api/admin/patient-links/{created['id']}",
        headers=_auth(admin["access_token"]),
    )
    assert revoked.status_code == 200
    assert revoked.get_json()["status"] == "revoked"


def test_self_link_rejected(client):
    manager = _signup(client, MANAGER)
    response = client.post(
        "/api/patients/me/dependent-links",
        json={"email": "ada@example.com", "relationship": "other"},
        headers=_auth(manager["access_token"]),
    )
    assert response.status_code == 422


def _user_id(app, email: str) -> str:
    with app.app_context():
        return User.query.filter_by(email=email).first().id
