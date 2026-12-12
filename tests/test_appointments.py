from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.passwords import hash_password

IST = ZoneInfo("Asia/Kolkata")

PATIENT = {
    "name": "Ada Lovelace",
    "gender": "female",
    "date_of_birth": "10/12/1998",
    "phone_number": "+919876543210",
    "email": "ada@example.com",
    "password": "SecretPass1",
    "role": "patient",
}

PATIENT2 = {
    "name": "Alan Turing",
    "gender": "male",
    "date_of_birth": "23/06/1912",
    "phone_number": "+919876543299",
    "email": "alan@example.com",
    "password": "SecretPass1",
    "role": "patient",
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

WINDOWS = {
    "windows": [
        {"day_of_week": day, "start_time": "10:00", "end_time": "12:00"}
        for day in range(7)
    ]
}


@pytest.fixture
def app(tmp_path, monkeypatch):
    db_file = tmp_path / "appointments.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    application = create_app("testing")

    fixed_now = datetime(2026, 11, 23, 8, 0, tzinfo=IST)

    def fake_now_ist():
        return fixed_now

    def fake_now_utc_naive():
        return fixed_now.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)

    def fake_earliest():
        from datetime import timedelta

        return fake_now_utc_naive() + timedelta(minutes=30)

    monkeypatch.setattr("app.security.ist.now_ist", fake_now_ist)
    monkeypatch.setattr("app.security.ist.now_utc_naive", fake_now_utc_naive)
    monkeypatch.setattr("app.security.ist.earliest_bookable_utc", fake_earliest)
    monkeypatch.setattr("app.appointments.slots.earliest_bookable_utc", fake_earliest)
    monkeypatch.setattr("app.appointments.service.now_utc_naive", fake_now_utc_naive)
    monkeypatch.setattr("app.appointments.service.now_ist", fake_now_ist)
    monkeypatch.setattr("app.appointments.schemas.now_ist", fake_now_ist)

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
    return client.post(
        "/api/auth/login",
        json={"email": "admin@meditwin.local", "password": "AdminPass1"},
    ).get_json()["access_token"]


def _patient_token(client, payload=None):
    return client.post("/api/auth/signup", json=payload or PATIENT).get_json()[
        "access_token"
    ]


def _create_doctor(app, client):
    admin = _admin_token(app, client)
    created = client.post("/api/admin/doctors", json=DOCTOR, headers=_auth(admin))
    doctor_id = created.get_json()["doctor"]["id"]
    doctor_token = client.post(
        "/api/auth/login",
        json={"email": "mary@example.com", "password": "DoctorPass1"},
    ).get_json()["access_token"]
    return admin, doctor_id, doctor_token


def test_settings_availability_and_tokens(app, client):
    admin, doctor_id, doctor_token = _create_doctor(app, client)
    settings = client.put(
        "/api/doctors/me/schedule-settings",
        json={
            "slot_duration_minutes": 60,
            "slot_capacity": 2,
            "booking_horizon_days": 14,
        },
        headers=_auth(doctor_token),
    )
    assert settings.status_code == 200
    assert settings.get_json()["settings"]["slot_capacity"] == 2

    avail = client.put(
        "/api/doctors/me/availability",
        json=WINDOWS,
        headers=_auth(doctor_token),
    )
    assert avail.status_code == 200

    slots = client.get(f"/api/doctors/{doctor_id}/slots?date=23/11/2026")
    assert slots.status_code == 200
    body = slots.get_json()["slots"]
    assert [s["time"] for s in body] == ["10:00", "11:00"]
    assert body[0]["capacity"] == 2
    assert body[0]["remaining"] == 2

    p1 = _patient_token(client)
    p2 = _patient_token(client, PATIENT2)
    first = client.post(
        "/api/appointments",
        json={"doctor_id": doctor_id, "date": "23/11/2026", "time": "10:00"},
        headers=_auth(p1),
    )
    assert first.status_code == 201
    assert first.get_json()["appointment"]["token"] == "TKN#001"

    second = client.post(
        "/api/appointments",
        json={"doctor_id": doctor_id, "date": "23/11/2026", "time": "10:00"},
        headers=_auth(p2),
    )
    assert second.status_code == 201
    assert second.get_json()["appointment"]["token"] == "TKN#002"

    third = client.post(
        "/api/appointments",
        json={"doctor_id": doctor_id, "date": "23/11/2026", "time": "10:00"},
        headers=_auth(p1),
    )
    assert third.status_code == 409

    listed = client.get("/api/doctors?specialization=Neuro")
    assert listed.status_code == 200
    assert listed.get_json()["total"] == 1
    assert len(listed.get_json()["items"]) == 1

    linked = client.get("/api/patients/me/doctors", headers=_auth(p1))
    assert linked.status_code == 200
    assert linked.get_json()["total"] == 1

    appointment_id = first.get_json()["appointment"]["id"]
    cancelled = client.post(
        f"/api/doctors/me/appointments/{appointment_id}/cancel",
        headers=_auth(doctor_token),
    )
    assert cancelled.status_code == 200
    assert cancelled.get_json()["appointment"]["status"] == "cancelled"

    patients = client.get("/api/admin/patients", headers=_auth(admin))
    assert patients.status_code == 200
    assert patients.get_json()["total"] == 2

    appts = client.get("/api/admin/appointments", headers=_auth(admin))
    assert appts.status_code == 200
    assert appts.get_json()["total"] == 2


def test_hard_delete_doctor_cancels_and_removes(app, client):
    admin, doctor_id, doctor_token = _create_doctor(app, client)
    client.put(
        "/api/doctors/me/schedule-settings",
        json={"slot_capacity": 1},
        headers=_auth(doctor_token),
    )
    client.put(
        "/api/doctors/me/availability",
        json=WINDOWS,
        headers=_auth(doctor_token),
    )
    patient_token = _patient_token(client)
    booked = client.post(
        "/api/appointments",
        json={"doctor_id": doctor_id, "date": "23/11/2026", "time": "10:00"},
        headers=_auth(patient_token),
    )
    assert booked.status_code == 201

    deleted = client.delete(
        f"/api/admin/doctors/{doctor_id}?mode=hard",
        headers=_auth(admin),
    )
    assert deleted.status_code == 200
    missing = client.get(f"/api/admin/doctors/{doctor_id}", headers=_auth(admin))
    assert missing.status_code == 404


def test_patient_cannot_set_doctor_availability(app, client):
    _create_doctor(app, client)
    patient_token = _patient_token(client)
    response = client.put(
        "/api/doctors/me/availability",
        json=WINDOWS,
        headers=_auth(patient_token),
    )
    assert response.status_code == 403
