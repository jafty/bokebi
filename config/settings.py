import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("The SECRET_KEY environment variable is required")
DEBUG = os.getenv("DEBUG", "0") == "1"
ALLOWED_HOSTS = [host for host in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host]
CSRF_TRUSTED_ORIGINS = [url for url in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if url]
INSTALLED_APPS = [
    "config.admin.BokebiAdminConfig",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "surveys",
    "contacts",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.privacy.PublicHeaders",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "config.privacy.public_options",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {
    "default": dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
    "contacts": dj_database_url.parse(os.getenv("CONTACT_DATABASE_URL", f"sqlite:///{BASE_DIR / 'contacts.sqlite3'}")),
}
DATABASE_ROUTERS = ["contacts.router.ContactDatabaseRouter"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}}
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "contacts.email_backend.BrevoEmailBackend")
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "")
BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "")
EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "25"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "0") == "1"
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or BREVO_SENDER_EMAIL or "bokebi@localhost"
CONTACT_NOTIFICATION_RECIPIENTS = [
    address.strip()
    for address in os.getenv("CONTACT_NOTIFICATION_RECIPIENTS", "").split(",")
    if address.strip()
]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Europe/Paris"
SECURE_REFERRER_POLICY = "same-origin"
BOKEBI_PUBLIC_URL = os.getenv("BOKEBI_PUBLIC_URL", "https://www.bokebi.fr").rstrip("/")
BOKEBI_SIGNAL_URL = os.getenv("BOKEBI_SIGNAL_URL", "").strip()
BOKEBI_PAUSED = os.getenv("BOKEBI_PAUSED") == "1"
BOKEBI_DEFER_NOTIFICATIONS = os.getenv("BOKEBI_DEFER_NOTIFICATIONS") == "1"
BOKEBI_CONTROLLER = os.getenv("BOKEBI_CONTROLLER", "").strip()
BOKEBI_HOSTING_INFO = os.getenv("BOKEBI_HOSTING_INFO", "").strip()
BOKEBI_RETENTION_INFO = os.getenv("BOKEBI_RETENTION_INFO", "").strip()

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]
OTP_TOTP_ISSUER = "Bokebi"
OTP_ADMIN_HIDE_SENSITIVE_DATA = True
SESSION_COOKIE_AGE = 3600
CSRF_COOKIE_AGE = 3600
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SECURE_SSL_REDIRECT = os.getenv("BOKEBI_HTTPS", "0") == "1"
SECURE_HSTS_SECONDS = 31536000 if SECURE_SSL_REDIRECT else 0
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"safe": {"()": "config.privacy.SafeRequestFormatter"}},
    "handlers": {"safe": {"class": "logging.StreamHandler", "formatter": "safe"}},
    "loggers": {
        name: {"handlers": ["safe"], "level": "WARNING", "propagate": False}
        for name in ("django", "django.server", "django.request", "django.security")
    },
}
