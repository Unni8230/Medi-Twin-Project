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
flask --app wsgi run
```

Swagger UI: http://127.0.0.1:5000/apidocs/

The database file is `instance/meditwin.db`. Change `DATABASE_URL` when you move to PostgreSQL.

Set `ADMIN_NAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in `.env` before seeding. The seed command does nothing if that email already exists.

### Password reset email

Set `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, and `MAIL_DEFAULT_SENDER` to send OTP emails. If `MAIL_SERVER` is empty, the OTP is only stored in the in-memory outbox / server log (useful for local testing).

Password APIs:

- `POST /api/auth/change-password` — logged-in user, current + new password
- `POST /api/auth/forgot-password` — email only; sends a 6-digit OTP
- `POST /api/auth/reset-password` — email + OTP + new password

### Appointments (IST)

- Default slot duration **60 minutes**, capacity custom (tokens `TKN#001`…`TKN#999`), horizon **14 days**
- Schedule settings: `GET/PUT /api/doctors/me/schedule-settings` or admin `/api/admin/doctors/{id}/schedule-settings`
- Availability: `PUT /api/doctors/me/availability` or admin equivalent
- Patients search doctors: `GET /api/doctors?...&page=&page_size=`
- Free slots include `capacity` / `remaining`
- Patient book/reschedule/cancel: `/api/appointments`
- Doctor cancel/reschedule: `/api/doctors/me/appointments/{id}/cancel|reschedule`
- Soft/hard delete: `DELETE /api/admin/doctors/{id}?mode=soft|hard` and same for patients
- List GETs return `{items, page, page_size, total, total_pages}`

## Tests

```powershell
pytest
```
