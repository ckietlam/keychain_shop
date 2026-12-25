"""Shared settings for the JSON API."""

import os
from email.utils import formataddr
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
DEBUG = False
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
INSTALLED_APPS = [
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.orders",
    "apps.payments",
    "apps.notifications",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
APPEND_SLASH = False
LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "3306"),
        "NAME": os.getenv("DB_NAME", "craft3d"),
        "USER": os.getenv("DB_USER", "demo"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "OPTIONS": {"charset": "utf8mb4", "isolation_level": "read committed"},
        "TEST": {"CHARSET": "utf8mb4", "COLLATION": "utf8mb4_unicode_ci"},
    }
}
REST_FRAMEWORK = {
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["apps.core.renderers.PrismaJSONRenderer"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
SPECTACULAR_SETTINGS = {"TITLE": "Craft3D", "VERSION": "1.0.0"}

MIDDLEWARE.insert(1, "apps.core.middleware.http_policy")
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
TRUSTED_PROXIES = (
    os.getenv("TRUSTED_PROXIES", "").split(",") if os.getenv("TRUSTED_PROXIES") else []
)
CORS_ALLOWED_ORIGINS = list(
    filter(
        None,
        [
            "http://localhost:3000",
            "http://localhost:3001",
            os.getenv("NEXTAUTH_URL"),
            os.getenv("FRONTEND_URL"),
        ],
    )
)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
CORS_ALLOW_HEADERS = [
    "content-type",
    "authorization",
    "idempotency-key",
    "x-idempotency-key",
    "x-admin-key",
    "x-admin-token",
    "x-user-email",
    "x-user-id",
    "x-secret-key",
    "x-sepay-signature",
]
REST_FRAMEWORK["EXCEPTION_HANDLER"] = "apps.core.exceptions.api_exception"
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
        "null": {"class": "logging.NullHandler"},
    },
    "loggers": {
        "craft3d": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["null"], "propagate": False},
        "django.server": {"handlers": ["null"], "propagate": False},
    },
}
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
INTERNAL_API_SECRET = os.getenv("INTERNAL_API_SECRET", "")
NEXTAUTH_SECRET = os.getenv("NEXTAUTH_SECRET", "")
REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = [
    "apps.core.authentication.HeaderAuthentication"
]
BCRYPT_ROUNDS = 14
if os.getenv("DB_HOST") == "testdb":
    DATABASES["default"]["TEST"]["NAME"] = "test_craft3d"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
EMAIL_BACKEND = (
    "django.core.mail.backends.locmem.EmailBackend"
    if os.getenv("MOCK_EMAIL", "true").lower() == "true"
    else "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = os.getenv("MAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("MAIL_USERNAME", "")
EMAIL_HOST_PASSWORD = os.getenv("MAIL_PASSWORD", "")
if EMAIL_HOST == "smtp.gmail.com":
    # Google displays app passwords in four groups for readability.
    groups = EMAIL_HOST_PASSWORD.split()
    if len(groups) == 4 and all(len(group) == 4 for group in groups):
        EMAIL_HOST_PASSWORD = "".join(groups)
EMAIL_USE_SSL = EMAIL_PORT == 465
EMAIL_USE_TLS = not EMAIL_USE_SSL
EMAIL_TIMEOUT = 10
MAIL_FROM_ADDRESS = os.getenv("MAIL_FROM_ADDRESS", "noreply@example.invalid").strip()
MAIL_FROM_NAME = os.getenv("MAIL_FROM_NAME", "").strip()
DEFAULT_FROM_EMAIL = (
    formataddr((MAIL_FROM_NAME, MAIL_FROM_ADDRESS)) if MAIL_FROM_NAME else MAIL_FROM_ADDRESS
)
JWT_SECRET = os.getenv("JWT_SECRET", "")
REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"].append(
    "apps.accounts.tokens.JwtAuthentication"
)
REST_FRAMEWORK["URL_FORMAT_OVERRIDE"] = None
PUBLIC_UPLOADS = Path(os.getenv("PUBLIC_UPLOADS", BASE_DIR / "uploads" / "public"))
PRIVATE_UPLOADS = BASE_DIR / "uploads"
STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local")
AZURE_CONNECTION = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
AZURE_CONTAINERS = {
    "public": os.getenv("AZURE_STORAGE_CONTAINER_PUBLIC", ""),
    "private": os.getenv("AZURE_STORAGE_CONTAINER_PRIVATE", ""),
}
DEFAULT_MERCHANT_ID = os.getenv("DEFAULT_MERCHANT_ID", "").strip()
SEPAY_IPN_SECRET = os.getenv("SEPAY_IPN_SECRET", "")
SEPAY_ENV = os.getenv("SEPAY_ENV", "sandbox")
SEPAY_MERCHANT_ID = os.getenv("SEPAY_MERCHANT_ID", "")
SEPAY_SECRET_KEY = os.getenv("SEPAY_SECRET_KEY", "")
