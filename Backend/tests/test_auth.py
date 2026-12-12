import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.passwords import hash_password


PATIENT = {
    "name": "Ada Lovelace",
    "gender": "female",
    "date_of_birth": "10/12/1998",
    "phone_number": "+919876543210",
    "email": "ada@example.com",
    "password": "SecretPass1",
    "role": "patient",
}

CAREGIVER = {
    "name": "Grace Hopper",
    "gender": "female",
    "date_of_birth": "09/12/1906",
    "phone_number": "+919876543211",
    "email": "grace@example.com",
    "password": "SecretPass1",
    "role": "caregiver",
}

DOCTOR = {
    "name": "Mary Seacole",
    "gender": "female",
    "date_of_birth": "14/03/1985",
    "phone_number": "+919123456789",
    "email": "mary@example.com",
    "specialization": "Neurology",
    "password": "DoctorPass1",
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
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_patient_signup(client):
    response = client.post("/api/auth/signup", json=PATIENT)
    assert response.status_code == 201
    body = response.get_json()
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 900
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["role"] == "patient"
    assert body["user"]["date_of_birth"] == "10/12/1998"
    assert body["user"]["phone_number"] == "+919876543210"
    assert "id" not in body["user"]
    assert "country_code" not in body["user"]
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]


def test_caregiver_signup_rejected(client):
    response = client.post("/api/auth/signup", json=CAREGIVER)
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_doctor_cannot_self_signup(client):
    payload = {
        **PATIENT,
        "role": "doctor",
        "email": "doc@example.com",
        "phone_number": "+919000000001",
    }
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_phone_without_country_code_rejected(client):
    payload = {**PATIENT, "phone_number": "9876543210"}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422
    assert "phone_number" in response.get_json()["error"]["details"]


def test_non_indian_phone_rejected(client):
    payload = {**PATIENT, "phone_number": "+447700900123"}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422
    assert "phone_number" in response.get_json()["error"]["details"]


def test_bad_date_rejected(client):
    payload = {**PATIENT, "date_of_birth": "32/13/2000"}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422
    assert "date_of_birth" in response.get_json()["error"]["details"]


def test_future_date_rejected(client):
    payload = {**PATIENT, "date_of_birth": "01/01/2999"}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422


def test_weak_password_accepted_backend_does_not_check_strength(client):
    payload = {**PATIENT, "password": "password"}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 201


def test_empty_password_rejected(client):
    payload = {**PATIENT, "password": ""}
    response = client.post("/api/auth/signup", json=payload)
    assert response.status_code == 422


def test_login_and_me(client):
    client.post("/api/auth/signup", json=PATIENT)
    response = client.post(
        "/api/auth/login",
        json={"email": "Ada@Example.com", "password": "SecretPass1"},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert "id" not in body["user"]
    assert "country_code" not in body["user"]
    assert body["user"]["phone_number"] == "+919876543210"
    token = body["access_token"]
    me = client.get("/api/auth/me", headers=_auth(token))
    assert me.status_code == 200
    me_user = me.get_json()["user"]
    assert me_user["email"] == "ada@example.com"
    assert "id" in me_user
    assert "country_code" not in me_user


def test_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "unauthorized"


def test_invalid_login_message_is_generic(client):
    client.post("/api/auth/signup", json=PATIENT)
    response = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "WrongPass1"},
    )
    missing = client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "WrongPass1"},
    )
    assert response.status_code == 401
    assert missing.status_code == 401
    assert response.get_json()["error"]["message"] == missing.get_json()["error"]["message"]


def test_refresh_rotation_revokes_reused_token(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    first = client.post("/api/auth/refresh", json={"refresh_token": signup["refresh_token"]})
    assert first.status_code == 200
    rotated = first.get_json()
    assert "id" not in rotated["user"]
    assert "country_code" not in rotated["user"]
    reused = client.post("/api/auth/refresh", json={"refresh_token": signup["refresh_token"]})
    assert reused.status_code == 401
    after_reuse = client.post(
        "/api/auth/refresh", json={"refresh_token": rotated["refresh_token"]}
    )
    assert after_reuse.status_code == 401


def test_logout_revokes_access_and_refresh(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.post(
        "/api/auth/logout",
        json={"refresh_token": signup["refresh_token"]},
        headers=_auth(signup["access_token"]),
    )
    assert response.status_code == 200
    me = client.get("/api/auth/me", headers=_auth(signup["access_token"]))
    assert me.status_code == 401
    refresh = client.post("/api/auth/refresh", json={"refresh_token": signup["refresh_token"]})
    assert refresh.status_code == 401


def test_duplicate_email_conflict(client):
    client.post("/api/auth/signup", json=PATIENT)
    duplicate = {
        **PATIENT,
        "email": "ada@example.com",
        "phone_number": "+919876543299",
        "name": "Ada Duplicate",
    }
    response = client.post("/api/auth/signup", json=duplicate)
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "conflict"


def _admin_token(app, client):
    with app.app_context():
        admin = User(
            role="admin",
            name="MediTwin Admin",
            email="admin@meditwin.local",
            password_hash=hash_password("AdminPass1"),
            is_active=True,
        )
        db.session.add(admin)
        db.session.commit()
    login = client.post(
        "/api/auth/login",
        json={"email": "admin@meditwin.local", "password": "AdminPass1"},
    )
    return login.get_json()["access_token"]


def test_admin_creates_and_reads_doctor(app, client):
    token = _admin_token(app, client)
    created = client.post("/api/admin/doctors", json=DOCTOR, headers=_auth(token))
    assert created.status_code == 201
    doctor = created.get_json()["doctor"]
    assert doctor["role"] == "doctor"
    assert doctor["specialization"] == "Neurology"
    assert doctor["phone_number"] == "+919123456789"
    assert "id" in doctor
    assert "country_code" not in doctor
    assert "password" not in doctor
    listed = client.get("/api/admin/doctors", headers=_auth(token))
    assert listed.status_code == 200
    assert listed.get_json()["total"] == 1
    assert len(listed.get_json()["items"]) == 1
    detail = client.get(f"/api/admin/doctors/{doctor['id']}", headers=_auth(token))
    assert detail.status_code == 200
    assert detail.get_json()["doctor"]["email"] == "mary@example.com"
    login = client.post(
        "/api/auth/login",
        json={"email": "mary@example.com", "password": "DoctorPass1"},
    )
    assert login.status_code == 200
    assert "id" not in login.get_json()["user"]


def test_patient_cannot_create_doctor(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.post(
        "/api/admin/doctors",
        json=DOCTOR,
        headers=_auth(signup["access_token"]),
    )
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "forbidden"


def test_admin_patch_and_delete_doctor(app, client):
    token = _admin_token(app, client)
    created = client.post("/api/admin/doctors", json=DOCTOR, headers=_auth(token))
    doctor_id = created.get_json()["doctor"]["id"]

    patched = client.patch(
        f"/api/admin/doctors/{doctor_id}",
        json={"specialization": "Cardiology", "password": "NewDoctorPass1"},
        headers=_auth(token),
    )
    assert patched.status_code == 200
    assert patched.get_json()["doctor"]["specialization"] == "Cardiology"

    login = client.post(
        "/api/auth/login",
        json={"email": "mary@example.com", "password": "NewDoctorPass1"},
    )
    assert login.status_code == 200

    deleted = client.delete(f"/api/admin/doctors/{doctor_id}", headers=_auth(token))
    assert deleted.status_code == 200
    assert deleted.get_json()["doctor"]["is_active"] is False

    blocked = client.post(
        "/api/auth/login",
        json={"email": "mary@example.com", "password": "NewDoctorPass1"},
    )
    assert blocked.status_code == 401

    empty = client.patch(
        f"/api/admin/doctors/{doctor_id}",
        json={},
        headers=_auth(token),
    )
    assert empty.status_code == 422


def test_change_password(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.post(
        "/api/auth/change-password",
        json={"current_password": "SecretPass1", "new_password": "SecretPass2"},
        headers=_auth(signup["access_token"]),
    )
    assert response.status_code == 200
    old_login = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "SecretPass1"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "SecretPass2"},
    )
    assert new_login.status_code == 200
    refresh = client.post(
        "/api/auth/refresh", json={"refresh_token": signup["refresh_token"]}
    )
    assert refresh.status_code == 401


def test_forgot_and_reset_password(app, client):
    client.post("/api/auth/signup", json=PATIENT)
    forgot = client.post("/api/auth/forgot-password", json={"email": "ada@example.com"})
    assert forgot.status_code == 200
    assert "password reset code" in forgot.get_json()["message"].lower()

    with app.app_context():
        otp = app.extensions["outbox"][-1]["otp"]

    reset = client.post(
        "/api/auth/reset-password",
        json={
            "email": "ada@example.com",
            "otp": otp,
            "new_password": "ResetPass1",
        },
    )
    assert reset.status_code == 200
    login = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "ResetPass1"},
    )
    assert login.status_code == 200


def test_validation_error_message_shows_first_field_error(client):
    response = client.post(
        "/api/auth/signup", json={**PATIENT, "phone_number": "9876543210"}
    )
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == (
        "Phone number must be an Indian number in +91XXXXXXXXXX format."
    )
    assert "phone_number" in error["details"]


def test_patient_edits_own_profile(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    headers = _auth(signup["access_token"])
    response = client.patch(
        "/api/auth/me",
        json={
            "name": "  Ada Byron  ",
            "gender": "other",
            "date_of_birth": "11/12/1998",
            "phone_number": "+919876543299",
        },
        headers=headers,
    )
    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["name"] == "Ada Byron"
    assert user["gender"] == "other"
    assert user["date_of_birth"] == "11/12/1998"
    assert user["phone_number"] == "+919876543299"
    assert user["email"] == "ada@example.com"

    me = client.get("/api/auth/me", headers=headers).get_json()["user"]
    assert me["phone_number"] == "+919876543299"


def test_profile_edit_partial_update_keeps_other_fields(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.patch(
        "/api/auth/me",
        json={"name": "Ada L"},
        headers=_auth(signup["access_token"]),
    )
    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["name"] == "Ada L"
    assert user["phone_number"] == "+919876543210"


def test_profile_edit_ignores_email_and_role(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.patch(
        "/api/auth/me",
        json={"email": "hacked@example.com", "role": "admin", "name": "Ada"},
        headers=_auth(signup["access_token"]),
    )
    assert response.status_code == 422
    assert response.get_json()["error"]["details"]["email"]

    response = client.patch(
        "/api/auth/me",
        json={"name": "Ada"},
        headers=_auth(signup["access_token"]),
    )
    assert response.get_json()["user"]["email"] == "ada@example.com"
    assert response.get_json()["user"]["role"] == "patient"


def test_profile_edit_rejects_empty_body(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    response = client.patch(
        "/api/auth/me", json={}, headers=_auth(signup["access_token"])
    )
    assert response.status_code == 422


def test_profile_edit_rejects_duplicate_phone(client):
    client.post("/api/auth/signup", json=PATIENT)
    other = client.post(
        "/api/auth/signup",
        json={**PATIENT, "email": "bob@example.com", "phone_number": "+919876543299"},
    ).get_json()
    response = client.patch(
        "/api/auth/me",
        json={"phone_number": "+919876543210"},
        headers=_auth(other["access_token"]),
    )
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "conflict"


def test_profile_edit_validates_phone_and_dob(client):
    signup = client.post("/api/auth/signup", json=PATIENT).get_json()
    headers = _auth(signup["access_token"])
    bad_phone = client.patch(
        "/api/auth/me", json={"phone_number": "9876543210"}, headers=headers
    )
    assert bad_phone.status_code == 422
    bad_dob = client.patch(
        "/api/auth/me", json={"date_of_birth": "01/01/2999"}, headers=headers
    )
    assert bad_dob.status_code == 422


def test_profile_edit_requires_auth(client):
    response = client.patch("/api/auth/me", json={"name": "Ada"})
    assert response.status_code == 401


def test_admin_cannot_use_profile_edit(app, client):
    admin = _admin_token(app, client)
    response = client.patch(
        "/api/auth/me", json={"name": "Root"}, headers=_auth(admin)
    )
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "forbidden"


def test_doctor_edits_own_profile(app, client):
    with app.app_context():
        from app.models.schedule_settings import DoctorScheduleSettings

        doctor = User(
            role="doctor",
            name="Mary Seacole",
            email="mary@example.com",
            gender="female",
            phone_number="+919123456789",
            specialization="Neurology",
            password_hash=hash_password("DoctorPass1"),
            is_active=True,
        )
        db.session.add(doctor)
        db.session.flush()
        db.session.add(DoctorScheduleSettings(doctor_id=doctor.id))
        db.session.commit()
    login = client.post(
        "/api/auth/login",
        json={"email": "mary@example.com", "password": "DoctorPass1"},
    ).get_json()
    response = client.patch(
        "/api/auth/me",
        json={"name": "Mary S.", "phone_number": "+919123456700"},
        headers=_auth(login["access_token"]),
    )
    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["name"] == "Mary S."
    assert user["role"] == "doctor"
    assert user["specialization"] == "Neurology"


def test_forgot_password_includes_otp_only_in_debug(app, client):
    client.post("/api/auth/signup", json=PATIENT)

    app.debug = False
    hidden = client.post("/api/auth/forgot-password", json={"email": "ada@example.com"})
    assert "otp" not in hidden.get_json()

    app.debug = True
    shown = client.post("/api/auth/forgot-password", json={"email": "ada@example.com"})
    assert shown.status_code == 200
    assert len(shown.get_json()["otp"]) == 6
    app.debug = False


def test_forgot_password_unknown_email_returns_error(app, client):
    response = client.post(
        "/api/auth/forgot-password", json={"email": "missing@example.com"}
    )
    assert response.status_code == 404
    error = response.get_json()["error"]
    assert error["code"] == "not_found"
    assert error["message"] == "No account found with that email."
    assert not app.extensions.get("outbox")


def test_reset_password_rejects_bad_otp(app, client):
    client.post("/api/auth/signup", json=PATIENT)
    client.post("/api/auth/forgot-password", json={"email": "ada@example.com"})
    response = client.post(
        "/api/auth/reset-password",
        json={
            "email": "ada@example.com",
            "otp": "000000",
            "new_password": "ResetPass1",
        },
    )
    assert response.status_code == 401


def test_security_headers(client):
    response = client.get("/api/auth/me")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "Server" not in response.headers
