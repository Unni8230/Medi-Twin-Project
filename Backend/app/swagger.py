SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "MediTwin API",
        "description": (
            "Authentication, doctor schedules, appointments, and patient dependent links. "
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
            "description": "Signup, login, refresh, logout, current user, profile edit, and password",
        },
        {"name": "Admin", "description": "Admin-only doctor accounts and schedules"},
        {"name": "Doctors", "description": "Doctor search, slots, availability, and doctor views"},
        {"name": "Appointments", "description": "Patient booking, reschedule, and cancel"},
        {
            "name": "Patients",
            "description": "Patient linked doctors and dependent/parent links",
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
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "password",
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
                "password": {"type": "string", "example": "SecretPass1"},
                "role": {"type": "string", "enum": ["patient"], "example": "patient"},
            },
        },
        "LoginRequest": {
            "type": "object",
            "required": ["email", "password"],
            "properties": {
                "email": {"type": "string", "example": "ada@example.com"},
                "password": {"type": "string", "example": "SecretPass1"},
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
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "specialization",
                "password",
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
                "password": {"type": "string", "example": "DoctorPass1"},
            },
        },
        "DoctorUpdateRequest": {
            "type": "object",
            "description": "Partial update. Send at least one field.",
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
                "password": {"type": "string", "example": "NewDoctorPass1"},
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
                "Partial update for patients and doctors. Send at least one field. "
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
            "required": ["current_password", "new_password"],
            "properties": {
                "current_password": {"type": "string", "example": "SecretPass1"},
                "new_password": {"type": "string", "example": "SecretPass2"},
            },
        },
        "ForgotPasswordRequest": {
            "type": "object",
            "required": ["email"],
            "properties": {
                "email": {"type": "string", "example": "ada@example.com"},
            },
        },
        "ResetPasswordRequest": {
            "type": "object",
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
            "properties": {"doctor": {"$ref": "#/definitions/DoctorPublic"}},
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
            "properties": {
                "slots": {"type": "array", "items": {"$ref": "#/definitions/Slot"}}
            },
        },
        "BookAppointmentRequest": {
            "type": "object",
            "required": ["doctor_id", "date", "time"],
            "properties": {
                "doctor_id": {"type": "string"},
                "date": {"type": "string", "example": "24/11/2026"},
                "time": {"type": "string", "example": "10:00"},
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
            "description": "Who the dependent is relative to the manager.",
        },
        "PatientLink": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Link id. Use this for revoke endpoints.",
                },
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {
                    "type": "string",
                    "enum": ["pending", "active", "revoked"],
                },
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
                "manager_name": {"type": "string"},
                "dependent_name": {"type": "string"},
            },
        },
        "CreateDependentRequest": {
            "type": "object",
            "required": [
                "name",
                "gender",
                "date_of_birth",
                "phone_number",
                "email",
                "password",
                "relationship",
            ],
            "properties": {
                "name": {"type": "string", "example": "Alan Turing"},
                "gender": {"type": "string", "enum": ["male", "female", "other"]},
                "date_of_birth": {"type": "string", "example": "23/06/2012"},
                "phone_number": {"type": "string", "example": "+919876543299"},
                "email": {"type": "string", "example": "alan@example.com"},
                "password": {"type": "string", "example": "SecretPass1"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "LinkDependentRequest": {
            "type": "object",
            "required": ["email", "relationship"],
            "properties": {
                "email": {"type": "string", "example": "alan@example.com"},
                "relationship": {"$ref": "#/definitions/Relationship"},
            },
        },
        "ConfirmDependentLinkRequest": {
            "type": "object",
            "required": ["otp"],
            "properties": {
                "email": {"type": "string", "example": "alan@example.com"},
                "link_id": {"type": "string"},
                "otp": {"type": "string", "example": "123456"},
            },
        },
        "DependentCard": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Link id. Use with DELETE /patients/me/dependents/{id}.",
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
        "ParentCard": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Link id. Use with DELETE /patients/me/parents/{id}.",
                },
                "name": {"type": "string", "example": "Ada Lovelace"},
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
        "DependentCreatedResponse": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "email": {"type": "string"},
                "gender": {"type": "string"},
                "date_of_birth": {"type": "string"},
                "phone_number": {"type": "string"},
                "relationship": {"$ref": "#/definitions/Relationship"},
                "status": {"type": "string", "example": "active"},
            },
        },
        "LinkDependentResponse": {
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
        "PaginatedDependentList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/DependentCard"},
                },
                "page": {"type": "integer"},
                "page_size": {"type": "integer"},
                "total": {"type": "integer"},
                "total_pages": {"type": "integer"},
            },
        },
        "PaginatedParentList": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/ParentCard"},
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
