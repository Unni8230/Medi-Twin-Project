import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"

# Load .env before any class attribute reads os.getenv (existing values win).
load_dotenv(BASE_DIR / ".env")


def resolve_database_url(url: str) -> str:
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        return url
    path = url[len(prefix) :]
    if path in {"", ":memory:"}:
        return url
    candidate = Path(path)
    if candidate.is_absolute():
        return prefix + candidate.as_posix()
    absolute = (BASE_DIR / candidate).resolve()
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return prefix + absolute.as_posix()


def _database_url() -> str:
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    configured = os.getenv("DATABASE_URL")
    if configured:
        return resolve_database_url(configured)
    return resolve_database_url(f"sqlite:///{(INSTANCE_DIR / 'meditwin.db').as_posix()}")


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me-before-any-real-use")
    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY", "dev-jwt-secret-change-me-before-any-real-use"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Token lifetimes in minutes, set in .env (defaults: 15 min access, 7 days refresh).
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "15"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_REFRESH_TOKEN_MINUTES", "10080"))
    )
    JWT_TOKEN_LOCATION = ["headers", "json"]
    JWT_HEADER_TYPE = "Bearer"
    JWT_REFRESH_JSON_KEY = "refresh_token"
    MAX_CONTENT_LENGTH = 256 * 1024
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_HEADERS_ENABLED = True
    JSON_SORT_KEYS = False
    PASSWORD_RESET_OTP_MINUTES = 10
    PASSWORD_RESET_OTP_MAX_ATTEMPTS = 5
    MAIL_SERVER = os.getenv("MAIL_SERVER", "")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "true").lower() in {"1", "true", "yes"}
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "MediTwin <noreply@meditwin.local>")
    MAIL_SUPPRESS_SEND = os.getenv("MAIL_SUPPRESS_SEND", "false").lower() in {
        "1",
        "true",
        "yes",
    }


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    RATELIMIT_ENABLED = False
    MAIL_SUPPRESS_SEND = True
    SECRET_KEY = "test-secret-key-for-auth-module-only"
    JWT_SECRET_KEY = "test-jwt-secret-key-must-be-32-bytes"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(minutes=10080)


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
}
