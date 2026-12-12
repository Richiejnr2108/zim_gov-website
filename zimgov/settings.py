"""
Django settings for the Zim.gov passport renewal portal.
"""
import os
import sys
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default):
    return os.environ.get(name, "1" if default else "0") == "1"


# SECURITY: set DJANGO_SECRET_KEY and DJANGO_DEBUG=0 in production.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me-before-deploying"
)
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o]

# Render sets this automatically, e.g. zim-gov.onrender.com
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")

SITE_NAME = "Zim.gov"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "accounts",
    "passports",
    "payments",
    "chatbot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "zimgov.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "passports.context_processors.site",
                "core.context_processors.site_chrome",
            ],
        },
    },
]

WSGI_APPLICATION = "zimgov.wsgi.application"

# Uses DATABASE_URL (e.g. PostgreSQL on Render) if set, otherwise local SQLite.
DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600
    )
}

# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------
AUTHENTICATION_BACKENDS = ["accounts.backends.EmailBackend"]
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:dashboard"
LOGOUT_REDIRECT_URL = "core:home"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Brute-force protection on the sign-in form.
LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60

PASSWORD_RESET_TIMEOUT = 60 * 60  # reset links valid for 1 hour

# --------------------------------------------------------------------------
# Cookies & sessions
# --------------------------------------------------------------------------
# Sessions expire after 30 minutes of inactivity unless "Keep me signed in"
# is ticked (then 14 days). SESSION_SAVE_EVERY_REQUEST makes it a sliding window.
SESSION_COOKIE_NAME = "zg_session"
SESSION_COOKIE_AGE = 30 * 60
SESSION_REMEMBER_ME_AGE = 14 * 24 * 60 * 60
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_NAME = "zg_csrftoken"
CSRF_COOKIE_HTTPONLY = True  # JS reads the token from the page's hidden input instead
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = not DEBUG

# Our own consent cookie (see core/cookies.py)
COOKIE_CONSENT_NAME = "zg_cookie_consent"
COOKIE_CONSENT_MAX_AGE = 365 * 24 * 60 * 60

# --------------------------------------------------------------------------
# HTTPS / security headers (enabled automatically when DEBUG is off)
# --------------------------------------------------------------------------
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# --------------------------------------------------------------------------
# Email (console in development: password reset links print in the terminal)
# --------------------------------------------------------------------------
EMAIL_BACKEND = os.environ.get(
    "DJANGO_EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend" if DEBUG else "django.core.mail.backends.smtp.EmailBackend",
)
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "no-reply@zim.gov.local")

# --------------------------------------------------------------------------
# Payments
# --------------------------------------------------------------------------
# "mock" = built-in simulator for development; "cbz" = CBZ Bank adapter
# (fill in payments/gateways/cbz.py from CBZ's merchant integration docs).
PAYMENT_GATEWAY = os.environ.get("PAYMENT_GATEWAY", "mock")
PAYMENT_CURRENCY = "USD"
PAYMENTS_ALLOW_MOCK = env_bool("PAYMENTS_ALLOW_MOCK", DEBUG)
CBZ = {
    "BASE_URL": os.environ.get("CBZ_BASE_URL", ""),
    "MERCHANT_ID": os.environ.get("CBZ_MERCHANT_ID", ""),
    "API_KEY": os.environ.get("CBZ_API_KEY", ""),
    "WEBHOOK_SECRET": os.environ.get("CBZ_WEBHOOK_SECRET", ""),
    "TIMEOUT": 20,
}
# Shared secret the simulator uses to sign its notifications.
MOCK_GATEWAY_SECRET = os.environ.get("MOCK_GATEWAY_SECRET", SECRET_KEY)

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Harare"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
if DEBUG or "test" in sys.argv:
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Only files under MEDIA_ROOT/public/ (carousel pictures etc.) are served
# directly. Applicant documents are served through an access-checked view.
PUBLIC_MEDIA_PREFIX = "public/"
# On hosts with no separate web server (e.g. Render), let Django serve
# MEDIA_ROOT/public/ only. Applicant documents still go through the checked view.
SERVE_PUBLIC_MEDIA = env_bool("DJANGO_SERVE_PUBLIC_MEDIA", False)

# Uploaded photos/scans: keep them small.
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
