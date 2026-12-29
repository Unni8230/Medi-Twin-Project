import os

import click
from dotenv import load_dotenv
from flasgger import Swagger
from app.config import BASE_DIR, CONFIGS, _database_url
from app.errors import register_error_handlers
from app.extensions import cors, db, jwt, limiter, migrate
from app.models.user import User
from app.security.headers import register_security_headers
from app.security.jwt import register_jwt_callbacks
from app.security.passwords import hash_password
from app.swagger import SWAGGER_TEMPLATE

load_dotenv(BASE_DIR / ".env")


def create_app(config_name: str | None = None):
    from flask import Flask

    app = Flask(__name__)
    selected = config_name or os.getenv("FLASK_CONFIG", "development")
    app.config.from_object(CONFIGS[selected])
    database_url = _database_url()
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    if database_url.startswith("sqlite"):
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "connect_args": {"check_same_thread": False}
        }

    db.init_app(app)
    from app import models  # noqa: F401

    migrate.init_app(app, db)
    jwt.init_app(app)
    register_jwt_callbacks(jwt)
    limiter.init_app(app)
    origins = app.config["CORS_ORIGINS"]
    origin_list = origins if origins.strip() == "*" else [item.strip() for item in origins.split(",") if item.strip()]
    cors.init_app(app, resources={r"/api/*": {"origins": origin_list}})
    register_error_handlers(app)
    register_security_headers(app)

    from app.admin.routes import admin_bp
    from app.appointments.routes import appointments_bp
    from app.auth.routes import auth_bp
    from app.caregivers.routes import caregivers_bp
    from app.doctors.routes import doctors_bp
    from app.patients.routes import patients_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(doctors_bp, url_prefix="/api/doctors")
    app.register_blueprint(appointments_bp, url_prefix="/api/appointments")
    app.register_blueprint(patients_bp, url_prefix="/api/patients")
    app.register_blueprint(caregivers_bp, url_prefix="/api/caregivers")
    Swagger(app, template=SWAGGER_TEMPLATE)
    _register_cli(app)
    return app


def _register_cli(app):
    @app.cli.command("seed-admin")
    def seed_admin():
        """Create the first admin from ADMIN_NAME, ADMIN_EMAIL, and ADMIN_PASSWORD."""
        name = os.getenv("ADMIN_NAME", "").strip()
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not name or not email or not password:
            raise click.ClickException(
                "ADMIN_NAME, ADMIN_EMAIL, and ADMIN_PASSWORD are required."
            )
        existing = User.query.filter_by(email=email).first()
        if existing is not None:
            click.echo("Admin already exists.")
            return
        admin = User(
            role="admin",
            name=name,
            email=email,
            password_hash=hash_password(password),
            is_active=True,
        )
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Admin created: {email}")

    @app.cli.command("seed-demo-patients")
    def seed_demo_patients():
        """Create a demo patient with one caregiver (idempotent)."""
        from datetime import date

        from app.auth.service import create_user
        from app.models.patient_link import PatientLink
        from app.security.time import utcnow

        patient = User.query.filter_by(email="patient.a@example.com").first()
        if patient is None:
            patient = create_user(
                role="patient",
                name="Demo Patient A",
                email="patient.a@example.com",
                password="DemoPass1",
                gender="female",
                date_of_birth=date(1985, 6, 15),
                phone_number="+919000000101",
            )
            click.echo("Created patient A: patient.a@example.com")
        else:
            click.echo("Patient A already exists: patient.a@example.com")

        caregiver = User.query.filter_by(email="caregiver.a@example.com").first()
        if caregiver is None:
            caregiver = create_user(
                role="caregiver",
                name="Demo Caregiver A",
                email="caregiver.a@example.com",
                password="DemoPass1",
                gender="male",
                date_of_birth=date(1980, 4, 2),
                phone_number="+919000000201",
            )
            click.echo("Created caregiver A: caregiver.a@example.com")
        else:
            click.echo("Caregiver A already exists: caregiver.a@example.com")

        existing_link = PatientLink.query.filter_by(
            manager_id=caregiver.id, dependent_id=patient.id, status="active"
        ).first()
        if existing_link is None:
            db.session.add(
                PatientLink(
                    manager_id=caregiver.id,
                    dependent_id=patient.id,
                    relationship="father",
                    status="active",
                    accepted_at=utcnow(),
                )
            )
            db.session.commit()
            click.echo("Linked caregiver A to patient A.")
        else:
            click.echo("Caregiver A already linked to patient A.")

    @app.cli.command("seed-demo-doctor")
    def seed_demo_doctor():
        """Create a demo doctor (idempotent)."""
        from datetime import date

        from app.auth.service import create_user

        email = "doctor.a@example.com"
        doctor = User.query.filter_by(email=email).first()
        if doctor is not None:
            click.echo(f"Doctor already exists: {email}")
            return
        create_user(
            role="doctor",
            name="Demo Doctor A",
            email=email,
            gender="female",
            date_of_birth=date(1985, 3, 14),
            phone_number="+919000000401",
            specialization="Neurology",
        )
        click.echo(f"Created doctor A: {email}")
