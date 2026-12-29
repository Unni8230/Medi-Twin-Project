SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "MediTwin API",
        "description": (
            "Authentication, doctor schedules, appointments, and patient–caregiver links. "
            "Login is passwordless for every role (patient, caregiver, doctor, admin): "
            "1) POST /api/auth/otp with {email}  2) POST /api/auth/login with {email, otp}. "
            "Patients self-signup with no password. Caregivers cannot self-signup; a patient creates or links them. "
            "A patient has at most one caregiver. A caregiver may have many patients and can "
            "list, book, reschedule, and cancel that patient's appointments. "
            "All appointment date/times are IST (Asia/Kolkata). "
            "Send the access token as 'Authorization: Bearer <token>'."
        ),
        "version": "1.0.0",
    },
    "basePath": "/",
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT access token. Format: Bearer {token}",
        }
    },
    "tags": [
        {
            "name": "Auth",
            "description": (
                "Patient signup emails a verification OTP; the user is created only after POST /login. "
                "Later logins: POST /otp then POST /login. Also refresh, logout, me, and profile."
            ),
        },
        {
            "name": "Admin",
            "description": (
                "Admin-only doctor accounts and schedules. "
                "Creating a doctor does not set a password; the doctor logs in with email + OTP."
            ),
        },
        {
            "name": "Doctors",
            "description": (
                "Doctor search, availability, and slots. "
                "GET /api/doctors/{id}/slots returns a `doctor` array (that doctor) plus a `slots` array."
            ),
        },
        {
            "name": "Appointments",
            "description": "Patient booking plus caregiver booking on behalf of a linked patient",
        },
        {
            "name": "Patients",
            "description": "Patient linked doctors and the single caregiver link",
        },
        {
            "name": "Caregivers",
            "description": "Caregiver view of linked patients (view/remove only)",
        },
    ],
    "definitions": {
        "User": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "example": "6f1b4d2e-8c3a-4e91-9b2d-1a2b3c4d5e6f"},
                "role": {"type": "string", "enum": ["patient", "caregiver", "doctor", "admin"]},
                "name": {"type": "string", "example": "Ada Lovelace"},
                "email": {"type": "string", "example": "ada@example.com"},
                "gender": {"type": "string", "enum": ["male", "female", "other"]},
                "date_of_birth": {"type": "string", "example": "19/11/2000"},
                "phone_number": {"type": "string", "example": "+919876543210"},
                "specialization": {"type": "string", "example": "Neurology"},
                "is_active": {"type": "boolean", "example": True},
            },
        },
        "AuthUser": {
            "type": "object",
            "description": "User profile returned by signup, login, and refresh. No id field.",
            "properties": {
                "role": {"type": "string", "enum": ["patient", "caregiver", "doctor", "admin"]},
                "name": {"type": "string", "example": "Ada Lovelace"},
                "email": {"type": "string", "example": "ada@example.com"},
                "gender": {"type": "string", "enum": ["male", "female", "other"]},
                "date_of_birth": {"type": "string", "example": "19/11/2000"},
                "phone_number": {"type": "string", "example": "+919876543210"},
                "specialization": {"type": "string", "example": "Neurology"},
                "is_active": {"type": "boolean", "example": True},
            },
        },
        "SignupRequest": {
            "type": "object",
            "description": (
                "No password. Does not create the patient yet. Emails a verification OTP. "
                "The account is created only when POST /api/auth/login succeeds with that OTP."
            ),
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "role",
            ],
            "properties": {
                "name": {"type": "string", "example": "Ada Lovelace"},
                "gender": {"type": "string", "enum": ["male", "female", "other"], "example": "female"},
                "date_of_birth": {"type": "string", "example": "10/12/1998"},
                "phone_number": {
                    "type": "string",
                    "example": "+919876543210",
                    "description": "Indian mobile number: +91 followed by exactly 10 digits.",
                },
                "email": {"type": "string", "example": "ada@example.com"},
                "role": {
                    "type": "string",
                    "enum": ["patient"],
                    "example": "patient",
                    "description": "Only patient can self-signup. Caregivers are invited by a patient.",
                },
            },
        },
        "LoginOtpRequest": {
            "type": "object",
            "description": "Step 1 of login. Emails a 6-digit code. Same for patient, caregiver, doctor, and admin.",
            "required": ["email"],
            "properties": {
                "email": {"type": "string", "example": "ada@example.com"},
            },
        },
        "LoginOtpResponse": {
            "type": "object",
            "description": "Returned by POST /otp, POST /signup, and the /forgot-password alias.",
            "properties": {
                "message": {"type": "string", "example": "A login code has been sent to your email."},
                "email": {"type": "string", "example": "ada@example.com"},
                "otp": {
                    "type": "string",
                    "example": "123456",
                    "description": "Only present when debug mode is on. Use this value in POST /api/auth/login.",
                },
            },
        },
        "LoginRequest": {
            "type": "object",
            "description": (
                "Verify email OTP and issue tokens. Use after POST /api/auth/otp "
                "or after patient POST /api/auth/signup. No password."
            ),
            "required": ["email", "otp"],
            "properties": {
                "email": {"type": "string", "example": "ada@example.com"},
                "otp": {
                    "type": "string",
                    "example": "123456",
                    "description": "6-digit code from the login email (or from the /otp response in debug).",
                },
            },
        },
        "RefreshRequest": {
            "type": "object",
            "required": ["refresh_token"],
            "properties": {"refresh_token": {"type": "string"}},
        },
        "LogoutRequest": {
            "type": "object",
            "required": ["refresh_token"],
            "properties": {"refresh_token": {"type": "string"}},
        },
        "DoctorCreateRequest": {
            "type": "object",
            "description": "No password. The doctor logs in with POST /api/auth/otp then POST /api/auth/login.",
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "specialization",
            ],
            "properties": {
                "name": {"type": "string", "example": "Mary Seacole"},
                "gender": {"type": "string", "enum": ["male", "female", "other"], "example": "female"},
                "date_of_birth": {"type": "string", "example": "14/03/1985"},
                "phone_number": {
                    "type": "string",
                    "example": "+919123456789",
                    "description": "Indian mobile number: +91 followed by exactly 10 digits.",
                },
                "email": {"type": "string", "example": "mary@example.com"},
                "specialization": {"type": "string", "example": "Neurology"},
            },
        },
        "DoctorUpdateRequest": {
            "type": "object",
            "description": "Partial update. Send at least one field. No password; login is email + OTP.",
            "properties": {
                "name": {"type": "string", "example": "Mary Seacole"},
                "gender": {"type": "string", "enum": ["male", "female", "other"], "example": "female"},
                "date_of_birth": {"type": "string", "example": "14/03/1985"},
                "phone_number": {
                    "type": "string",
                    "example": "+919123456789",
                    "description": "Indian mobile number: +91 followed by exactly 10 digits.",
                },
                "email": {"type": "string", "example": "mary@example.com"},
                "specialization": {"type": "string", "example": "Cardiology"},
            },
        },
        "AuthResponse": {
            "type": "object",
            "properties": {
                "access_token": {"type": "string"},
                "refresh_token": {"type": "string"},
                "token_type": {"type": "string", "example": "Bearer"},
                "expires_in": {"type": "integer", "example": 900},
                "user": {"$ref": "#/definitions/AuthUser"},
            },
        },
        "UserResponse": {
            "type": "object",
            "properties": {"user": {"$ref": "#/definitions/User"}},
        },
        "DoctorResponse": {
            "type": "object",
            "properties": {"doctor": {"$ref": "#/definitions/User"}},
        },
        "DoctorListResponse": {
            "type": "object",
            "properties": {
                "doctors": {"type": "array", "items": {"$ref": "#/definitions/User"}}
            },
        },
        "ProfileUpdateRequest": {
            "type": "object",
            "description": (
                "Partial update for patients, caregivers, and doctors. Send at least one field. "
                "Email and role cannot be changed here."
            ),
            "properties": {
                "name": {"type": "string", "example": "Ada Lovelace"},
                "gender": {"type": "string", "enum": ["male", "female", "other"], "example": "female"},
                "date_of_birth": {"type": "string", "example": "10/12/1998"},
                "phone_number": {
                    "type": "string",
                    "example": "+919876543210",
                    "description": "Indian mobile number: +91 followed by exactly 10 digits.",
                },
            },
        },
        "ChangePasswordRequest": {
            "type": "object",
            "description": "Legacy. Does not affect login; all roles sign in with email + OTP.",
            "required": ["current_password", "new_password"],
            "properties": {
                "current_password": {"type": "string", "example": "SecretPass1"},
                "new_password": {"type": "string", "example": "SecretPass2"},
            },
        },
        "ResetPasswordRequest": {
            "type": "object",
            "description": "Legacy. Does not affect login; all roles sign in with email + OTP.",
            "required": ["email", "otp", "new_password"],
            "properties": {
                "email": {"type": "string", "example": "ada@example.com"},
                "otp": {"type": "string", "example": "123456"},
                "new_password": {"type": "string", "example": "SecretPass2"},
            },
        },
        "MessageResponse": {
            "type": "object",
            "properties": {"message": {"type": "string", "example": "Logged out."}},
        },
        "Error": {
            "type": "object",
            "properties": {
                "error": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string", "example": "validation_error"},
                        "message": {"type": "string"},
                        "details": {"type": "object"},
                    },
                }
            },
        },
        "AvailabilityWindow": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "day_of_week": {
                    "type": "integer",
                    "example": 0,
                    "description": "0=Monday ... 6=Sunday (IST)",
                },
                "start_time": {"type": "string", "example": "10:00"},
                "end_time": {"type": "string", "example": "13:00"},
            },
        },
        "AvailabilityReplaceRequest": {
            "type": "object",
            "required": ["windows"],
            "properties": {
                "windows": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["day_of_week", "start_time", "end_time"],
                        "properties": {
                            "day_of_week": {"type": "integer", "example": 0},
                            "start_time": {"type": "string", "example": "10:00"},
                            "end_time": {"type": "string", "example": "13:00"},
                        },
                    },
                }
            },
        },
        "AvailabilityResponse": {
            "type": "object",
            "properties": {
                "windows": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/AvailabilityWindow"},
                }
            },
        },
        "DoctorPublic": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "email": {"type": "string"},
                "phone_number": {"type": "string", "example": "+919123456789"},
                "specialization": {"type": "string", "example": "Neurology"},
                "is_active": {"type": "boolean"},
            },
        },
        "DoctorPublicResponse": {
            "type": "object",
            "properties": {
                "doctor": {"$ref": "#/definitions/DoctorPublic"},
                "booking_horizon_days": {
                    "type": "integer",
                    "example": 14,
                    "description": "How many days ahead this doctor can be booked, including today.",
                },
                "availability_dates": {
                    "type": "array",
                    "items": {"type": "string", "example": "29/12/2026"},
                    "description": (
                        "IST dates from today through the booking horizon that still have "
                        "at least one free slot."
                    ),
                },
            },
        },
        "DoctorListPublicResponse": {
            "type": "object",
            "properties": {
                "doctors": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/DoctorPublic"},
                }
            },
        },
        "PaginatedDoctorList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/DoctorPublic"},
                },
                "page": {"type": "integer", "example": 1},
                "page_size": {"type": "integer", "example": 20},
                "total": {"type": "integer", "example": 1},
                "total_pages": {"type": "integer", "example": 1},
            },
        },
        "PaginatedPatientList": {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"$ref": "#/definitions/User"}},
                "page": {"type": "integer"},
                "page_size": {"type": "integer"},
                "total": {"type": "integer"},
                "total_pages": {"type": "integer"},
            },
        },
        "PaginatedAppointmentList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/Appointment"},
                },
                "page": {"type": "integer"},
                "page_size": {"type": "integer"},
                "total": {"type": "integer"},
                "total_pages": {"type": "integer"},
            },
        },
        "ScheduleSettingsRequest": {
            "type": "object",
            "properties": {
                "slot_duration_minutes": {"type": "integer", "example": 60},
                "slot_capacity": {"type": "integer", "example": 30},
                "booking_horizon_days": {"type": "integer", "example": 14},
            },
        },
        "ScheduleSettingsResponse": {
            "type": "object",
            "properties": {
                "settings": {
                    "type": "object",
                    "properties": {
                        "doctor_id": {"type": "string"},
                        "slot_duration_minutes": {"type": "integer", "example": 60},
                        "slot_capacity": {"type": "integer", "example": 30},
                        "booking_horizon_days": {"type": "integer", "example": 14},
                    },
                }
            },
        },
        "Slot": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "example": "24/11/2026"},
                "time": {"type": "string", "example": "10:00"},
                "capacity": {"type": "integer", "example": 30},
                "booked_count": {"type": "integer", "example": 1},
                "remaining": {"type": "integer", "example": 29},
            },
        },
        "SlotListResponse": {
            "type": "object",
            "required": ["doctor", "slots"],
            "properties": {
                "doctor": {
                    "type": "array",
                    "description": "This doctor's public details as a separate array (one item).",
                    "items": {"$ref": "#/definitions/DoctorPublic"},
                    "example": [
                        {
                            "id": "6f1b4d2e-8c3a-4e91-9b2d-1a2b3c4d5e6f",
                            "name": "Dr Mary",
                            "email": "mary@example.com",
                            "phone_number": "+919000000401",
                            "specialization": "Neurology",
                            "is_active": True,
                        }
                    ],
                },
                "slots": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/Slot"},
                    "example": [
                        {
                            "date": "29/12/2026",
                            "time": "10:00",
                            "capacity": 30,
                            "booked_count": 0,
                            "remaining": 30,
                        }
                    ],
                },
            },
        },
        "BookAppointmentRequest": {
            "type": "object",
            "required": ["doctor_id", "date", "time"],
            "properties": {
                "doctor_id": {"type": "string"},
                "date": {"type": "string", "example": "24/11/2026"},
                "time": {"type": "string", "example": "10:00"},
                "patient_id": {
                    "type": "string",
                    "description": (
                        "Required when a caregiver books. "
                        "Patients omit this (always book for themselves)."
                    ),
                },
            },
        },
        "RescheduleAppointmentRequest": {
            "type": "object",
            "required": ["date", "time"],
            "properties": {
                "date": {"type": "string", "example": "25/11/2026"},
                "time": {"type": "string", "example": "10:30"},
            },
        },
        "Appointment": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "patient_id": {"type": "string"},
                "doctor_id": {"type": "string"},
                "booked_by_id": {
                    "type": "string",
                    "description": "User who created the booking (patient or caregiver).",
                },
                "date": {"type": "string", "example": "24/11/2026"},
                "time": {"type": "string", "example": "10:00"},
                "end_time": {"type": "string", "example": "11:00"},
                "status": {"type": "string", "enum": ["scheduled", "cancelled"]},
                "token": {"type": "string", "example": "TKN#001"},
                "token_seq": {"type": "integer", "example": 1},
                "cancelled_at": {"type": "string"},
                "patient": {"$ref": "#/definitions/User"},
                "doctor": {"$ref": "#/definitions/DoctorPublic"},
            },
        },
        "AppointmentResponse": {
            "type": "object",
            "properties": {"appointment": {"$ref": "#/definitions/Appointment"}},
        },
        "AppointmentListResponse": {
            "type": "object",
            "properties": {
                "appointments": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/Appointment"},
                }
            },
        },
        "LinkedPatientsResponse": {
            "type": "object",
            "properties": {
                "patients": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/User"},
                }
            },
        },
        "PatientResponse": {
            "type": "object",
            "properties": {"patient": {"$ref": "#/definitions/User"}},
        },
        "PatientListResponse": {
            "type": "object",
            "properties": {
                "patients": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/User"},
                }
            },
        },
        "Relationship": {
            "type": "string",
            "enum": [
                "father",
                "mother",
                "son",
                "daughter",
                "spouse",
                "sibling",
                "other",
            ],
            "description": "Who the caregiver is relative to the patient.",
        },
        "CaregiverLinkSummary": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Link id."},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {
                    "type": "string",
                    "enum": ["pending", "active", "revoked"],
                },
                "message": {"type": "string"},
            },
        },
        "AdminPatientLink": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {
                    "type": "string",
                    "enum": ["pending", "active", "revoked"],
                },
                "caregiver_name": {"type": "string"},
                "patient_name": {"type": "string"},
            },
        },
        "CreateCaregiverRequest": {
            "type": "object",
            "description": "No password. The new caregiver logs in with this email and OTP.",
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "relationship",
            ],
            "properties": {
                "name": {"type": "string", "example": "Ada Lovelace"},
                "gender": {"type": "string", "enum": ["male", "female", "other"]},
                "date_of_birth": {"type": "string", "example": "10/12/1975"},
                "phone_number": {"type": "string", "example": "+919876543299"},
                "email": {"type": "string", "example": "ada.care@example.com"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "LinkCaregiverRequest": {
            "type": "object",
            "required": ["email", "relationship"],
            "properties": {
                "email": {"type": "string", "example": "ada.care@example.com"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "ConfirmCaregiverLinkRequest": {
            "type": "object",
            "required": ["otp"],
            "properties": {
                "email": {"type": "string", "example": "ada.care@example.com"},
                "link_id": {"type": "string"},
                "otp": {"type": "string", "example": "123456"},
            },
        },
        "CaregiverCard": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Link id.",
                },
                "user_id": {
                    "type": "string",
                    "description": "Caregiver user id.",
                },
                "name": {"type": "string"},
                "email": {"type": "string"},
                "gender": {"type": "string"},
                "date_of_birth": {"type": "string"},
                "phone_number": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {
                    "type": "string",
                    "enum": ["pending", "active", "revoked"],
                },
            },
        },
        "CaregiverPatientCard": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Link id. Use with DELETE /caregivers/me/patients/{id}.",
                },
                "user_id": {
                    "type": "string",
                    "description": "Patient user id.",
                },
                "name": {"type": "string"},
                "email": {"type": "string"},
                "gender": {"type": "string"},
                "date_of_birth": {"type": "string"},
                "phone_number": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "PatientProfileCard": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Patient user id"},
                "name": {"type": "string"},
                "email": {"type": "string"},
                "gender": {"type": "string"},
                "date_of_birth": {"type": "string"},
                "phone_number": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "MyCaregiverResponse": {
            "type": "object",
            "properties": {
                "caregiver": {
                    "description": "The patient's one caregiver, or null.",
                    "x-nullable": True,
                    "$ref": "#/definitions/CaregiverCard",
                }
            },
        },
        "CaregiverCreatedResponse": {
            "type": "object",
            "description": "Account is active immediately. Caregiver logs in with email + OTP.",
            "properties": {
                "id": {"type": "string"},
                "user_id": {"type": "string"},
                "name": {"type": "string"},
                "email": {"type": "string"},
                "gender": {"type": "string"},
                "date_of_birth": {"type": "string"},
                "phone_number": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {"type": "string", "example": "active"},
                "message": {
                    "type": "string",
                    "example": "Caregiver invited. They log in with email and OTP.",
                },
            },
        },
        "LinkCaregiverResponse": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "id": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {"type": "string", "example": "pending"},
                "email": {"type": "string"},
                "otp": {
                    "type": "string",
                    "example": "123456",
                    "description": "Only present when debug mode is on.",
                },
            },
        },
        "PaginatedCaregiverPatientList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/CaregiverPatientCard"},
                },
                "page": {"type": "integer"},
                "page_size": {"type": "integer"},
                "total": {"type": "integer"},
                "total_pages": {"type": "integer"},
            },
        },
        "PaginatedPatientLinkList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/AdminPatientLink"},
                },
                "page": {"type": "integer"},
                "page_size": {"type": "integer"},
                "total": {"type": "integer"},
                "total_pages": {"type": "integer"},
            },
        },
        "PatientProfileResponse": {
            "type": "object",
            "properties": {
                "patient": {"$ref": "#/definitions/PatientProfileCard"},
            },
        },
    },
}
