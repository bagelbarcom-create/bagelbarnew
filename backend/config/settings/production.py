from decouple import config
from django.core.exceptions import ImproperlyConfigured

from .base import *
from .db import database_config_from_url


DEBUG = False
# Vercel provides the client IP in trusted request headers. The middleware
# still requires Vercel's own request marker before using those headers.
TRUST_VERCEL_PROXY = config("TRUST_VERCEL_PROXY", default=True, cast=bool)
ALLOWED_HOSTS = [
    host.strip() for host in config("ALLOWED_HOSTS", default="").split(",")
    if host.strip()
]

# POSTGRES_URL is injected by the Vercel Supabase integration and points at the
# shared transaction pooler. DATABASE_URL remains a generic fallback.
database_url = (
    config("POSTGRES_URL", default="").strip()
    or config("DATABASE_URL", default="").strip()
)
if not database_url:
    raise ImproperlyConfigured(
        "Set POSTGRES_URL (Supabase pooled) or DATABASE_URL for production."
    )
database_config = database_config_from_url(
    database_url,
    conn_max_age=config("DB_CONN_MAX_AGE", default=0, cast=int),
)
if not database_config.get("ENGINE"):
    raise ImproperlyConfigured("Database URL did not produce a valid ENGINE.")
DATABASES = {"default": database_config}

if not SECRET_KEY or SECRET_KEY == "django-insecure-change-this":
    raise ImproperlyConfigured("Set a production SECRET_KEY.")

MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in config("CORS_ALLOWED_ORIGINS", default="").split(",")
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True

# Same-origin admin/SOC forms normally pass without this, but Vercel preview
# domains and a separate frontend origin need explicit trusted origins.
if not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = list(CORS_ALLOWED_ORIGINS)

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
# Enable HSTS only after the production HTTPS domain is confirmed stable.
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=0, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = bool(SECURE_HSTS_SECONDS)
SECURE_HSTS_PRELOAD = bool(SECURE_HSTS_SECONDS)

GEOIP_PATH = config("GEOIP_PATH", default=str(BASE_DIR / "geoip"))
GEOIP2_DB_PATH = config("GEOIP2_DB_PATH", default="")
GEOIP_ASN_DB_PATH = config("GEOIP_ASN_DB_PATH", default="")
