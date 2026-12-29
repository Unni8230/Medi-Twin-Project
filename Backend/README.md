# MediTwin auth API

Flask API for patient, caregiver, doctor, and admin authentication.

## Setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask --app wsgi db upgrade
flask --app wsgi seed-admin
flask --app wsgi seed-demo-doctor
flask --app wsgi run
```

Swagger UI: http://127.0.0.1:5000/apidocs/

The database file is `instance/meditwin.db`. Change `DATABASE_URL` when you move to PostgreSQL.

Set `ADMIN_NAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in `.env` before seeding. The seed command does nothing if that email already exists. Admins log in with email + OTP like every other role.

### Login (email + OTP)

Every role (patient, caregiver, doctor, admin) signs in the same way. Signup does not take a password.

- `POST /api/auth/signup` — patient register; emails OTP; user is created only after login OTP
- `POST /api/auth/otp` — email only; sends a 6-digit login code
- `POST /api/auth/login` — `{email, otp}` (also verifies signup)

Set `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, and `MAIL_DEFAULT_SENDER` to send OTP emails. If `MAIL_SERVER` is empty, the OTP is only stored in the in-memory outbox / server log (useful for local testing).

Legacy password APIs (not used for login):

- `POST /api/auth/change-password` — logged-in user, current + new password
- `POST /api/auth/forgot-password` — alias of `/api/auth/otp`
- `POST /api/auth/reset-password` — email + OTP + new password (updates unused hash)

### Appointments (IST)

- Default slot duration **60 minutes**, capacity custom (tokens `TKN#001`…`TKN#999`), horizon **14 days**
- Schedule settings: `GET/PUT /api/doctors/me/schedule-settings` or admin `/api/admin/doctors/{id}/schedule-settings`
- Availability: `PUT /api/doctors/me/availability` or admin equivalent
- Patients and caregivers search doctors: `GET /api/doctors?...&page=&page_size=`
- Free slots include `capacity` / `remaining`
- Patient book/reschedule/cancel: `/api/appointments`
- Caregiver book/reschedule/cancel for a linked patient: same routes, send `patient_id`
- Patient caregiver: `GET/POST/DELETE /api/patients/me/caregiver` and `/api/patients/me/caregiver-links`
- Caregiver patients: `GET/DELETE /api/caregivers/me/patients`
- Doctor cancel/reschedule: `/api/doctors/me/appointments/{id}/cancel|reschedule`
- Soft/hard delete: `DELETE /api/admin/doctors/{id}?mode=soft|hard` and same for patients
- List GETs return `{items, page, page_size, total, total_pages}`

## Tests

```powershell
pytest
```
