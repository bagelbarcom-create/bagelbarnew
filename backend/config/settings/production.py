from decouple import config
from django.core.exceptions import ImproperlyConfigured

from .base import *
import dj_database_url


DEBUG = False
ALLOWED_HOSTS = [
    host.strip() for host in config("ALLOWED_HOSTS", default="").split(",")
    if host.strip()
]

database_url = config("DATABASE_URL", default="").strip()
if not database_url:
    raise ImproperlyConfigured("DATABASE_URL must be configured for production.")
database_config = dj_database_url.parse(database_url, conn_max_age=600)
if not database_config.get("ENGINE"):
    raise ImproperlyConfigured(
        "DATABASE_URL did not produce a valid database ENGINE."
    )
database_config.setdefault("OPTIONS", {})["sslmode"] = "require"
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

GEOIP_PATH = config("GEOIP_PATH", default=str(BASE_DIR / "geoip"))
GEOIP2_DB_PATH = config("GEOIP2_DB_PATH", default="")
GEOIP_ASN_DB_PATH = config("GEOIP_ASN_DB_PATH", default="")
