import logging
import smtplib
from email.message import EmailMessage

from flask import current_app

logger = logging.getLogger(__name__)


def _deliver_email(to_email: str, subject: str, body: str, *, otp: str | None = None) -> None:
    payload = {"to": to_email, "subject": subject, "body": body}
    if otp is not None:
        payload["otp"] = otp
        if current_app.debug:
            print(f"\n{'=' * 40}\nOTP for {to_email}: {otp}\n{'=' * 40}\n", flush=True)
            logger.info("OTP for %s: %s", to_email, otp)

    if current_app.config.get("TESTING") or current_app.config.get("MAIL_SUPPRESS_SEND"):
        mailbox = current_app.extensions.setdefault("outbox", [])
        mailbox.append(payload)
        logger.info("Email for %s captured in outbox (%s)", to_email, subject)
        return

    host = current_app.config.get("MAIL_SERVER")
    if not host:
        mailbox = current_app.extensions.setdefault("outbox", [])
        mailbox.append(payload)
        logger.warning(
            "MAIL_SERVER is not configured. Email for %s was logged to outbox only.",
            to_email,
        )
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = current_app.config["MAIL_DEFAULT_SENDER"]
    message["To"] = to_email
    message.set_content(body)

    port = int(current_app.config.get("MAIL_PORT", 587))
    use_tls = bool(current_app.config.get("MAIL_USE_TLS", True))
    username = current_app.config.get("MAIL_USERNAME") or None
    password = current_app.config.get("MAIL_PASSWORD") or None

    with smtplib.SMTP(host, port, timeout=20) as smtp:
        if use_tls:
            smtp.starttls()
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)


def send_password_reset_otp(to_email: str, otp: str) -> None:
    send_login_otp(to_email, otp)


def send_login_otp(to_email: str, otp: str) -> None:
    subject = "MediTwin login code"
    body = (
        f"Your MediTwin login code is {otp}.\n\n"
        "It expires in 10 minutes. If you did not request this, ignore this email.\n"
    )
    _deliver_email(to_email, subject, body, otp=otp)


def send_patient_link_otp(to_email: str, otp: str, manager_name: str) -> None:
    subject = "MediTwin caregiver link verification"
    body = (
        f"{manager_name} wants to add you as their MediTwin caregiver.\n\n"
        f"Your verification code is {otp}. Share it with them to confirm the link.\n\n"
        "It expires in 10 minutes. If you did not expect this, ignore this email.\n"
    )
    _deliver_email(to_email, subject, body, otp=otp)


def send_caregiver_invite_otp(to_email: str, otp: str, patient_name: str) -> None:
    send_caregiver_added(to_email, patient_name, otp=otp)


def send_caregiver_added(to_email: str, patient_name: str, *, otp: str | None = None) -> None:
    subject = "MediTwin caregiver invite"
    body = (
        f"{patient_name} added you as their MediTwin caregiver.\n\n"
        "Open the app and log in with this email. We will send a one-time code.\n"
    )
    _deliver_email(to_email, subject, body, otp=otp)
