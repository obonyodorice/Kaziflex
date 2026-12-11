import os
from pathlib import Path
from urllib.parse import urlsplit

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent
from dotenv import load_dotenv

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = "django-insecure-kaziflex-development-key-change-me"
DEBUG = True
ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "rest_framework",
    "rest_framework.authtoken",
    "core",
    "accounts",
    "jobs",
    "workforce",
    "billing",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


MESSAGE_TAGS = {message_constants.ERROR: "danger"}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "api.pagination.StandardPagination",
    "EXCEPTION_HANDLER": "api.exceptions.kaziflex_exception_handler",
    "COERCE_DECIMAL_TO_STRING": False,
}

MPESA_CALLBACK_BASE_URL = os.environ.get("MPESA_CALLBACK_BASE_URL", "https://ceruminous-unevanescent-oliva.ngrok-free.dev")
MPESA_CALLBACK_HOST = urlsplit(MPESA_CALLBACK_BASE_URL).hostname
ALLOWED_HOSTS += ["localhost", "127.0.0.1", "[::1]"]
if MPESA_CALLBACK_HOST:
    ALLOWED_HOSTS.append(MPESA_CALLBACK_HOST)

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
if MPESA_CALLBACK_HOST:
    CSRF_TRUSTED_ORIGINS.append("https://" + MPESA_CALLBACK_HOST)

MPESA_CONSUMER_KEY = os.environ.get("MPESA_CONSUMER_KEY", "nQvAmhqWSrGehvKwqx1EeQx8585wtdNM5r8JPy1Alw1IXEvI")
MPESA_CONSUMER_SECRET = os.environ.get("MPESA_CONSUMER_SECRET", "InJJjOZapBA5glka4QdTog35JBRfipgUfhXh1DC12JyvlLfkS7LtfQF81OAnePKC")
MPESA_SHORTCODE = os.environ.get("MPESA_SHORTCODE", "174379")
MPESA_PASSKEY = os.environ.get("MPESA_PASSKEY", "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919")

MPESA_B2C_SHORTCODE = os.environ.get("MPESA_B2C_SHORTCODE", "600995")
MPESA_INITIATOR_USERNAME = os.environ.get("MPESA_INITIATOR_USERNAME", "testapi")
MPESA_INITIATOR_PASSWORD = os.environ.get("MPESA_INITIATOR_PASSWORD", "Safaricom123!!")
MPESA_CERTIFICATE_PATH = os.environ.get("MPESA_CERTIFICATE_PATH", str(BASE_DIR / "billing" / "SandboxCertificate.cer"))
MPESA_SECURITY_CREDENTIAL = os.environ.get("MPESA_SECURITY_CREDENTIAL", "iFk9cOvCkp7hlxRizGLx21s/g4oyuNy1p5glOwUTbqwHG0cBriZxU3iqdMDlap0jqE3xHDxKz2DeScbVI5zGN6LAvJ04lEmaJkyUegW9WzQi6AfjYtm6UaWy3G5uRhQFGn0KKKLewSJg8HIRZQDtdnRISUVaJbxAf3Pb5basTUBzbquHkLAH9tStrwj9mzHk10yrqsbLTjlrw0F8cWpMmlEEFewyZkN2o0radFKpQAVg6aOTwjcY0GzyDv2K0HC3JSQWLHi0k2P8JxMIVOaxWStAJ5EtRlGCsL0Y+H4xOIocXvkAOAa4jAulJm/ZGEzhNGe12Yp91nuySYQzTgPNAg==")
MPESA_SANDBOX_PAYOUT_PHONE = os.environ.get("MPESA_SANDBOX_PAYOUT_PHONE", "")