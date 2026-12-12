import logging
import smtplib
from email.message import EmailMessage

from flask import current_app

logger = logging.getLogger(__name__)


def _deliver_email(to_email: str, subject: str, body: str, *, otp: str | None = None) -> None:
    payload = {"to": to_email, "subject": subject, "body": body}
    if otp is not None:
        payload["otp"] = otp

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
    subject = "MediTwin password reset code"
    body = (
        f"Your MediTwin password reset code is {otp}.\n\n"
        "It expires in 10 minutes. If you did not request this, ignore this email.\n"
    )
    _deliver_email(to_email, subject, body, otp=otp)


def send_patient_link_otp(to_email: str, otp: str, manager_name: str) -> None:
    subject = "MediTwin patient link verification"
    body = (
        f"{manager_name} wants to link your MediTwin account under their care.\n\n"
        f"Your verification code is {otp}.\n\n"
        "It expires in 10 minutes. If you did not expect this, ignore this email.\n"
    )
    _deliver_email(to_email, subject, body, otp=otp)
