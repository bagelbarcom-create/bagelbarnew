"""Release/CI settings: production database settings for schema work.

The running app uses the Supabase pooled URL (``POSTGRES_URL``). Migrations,
the catalog fixture and admin bootstrap use the direct, non-pooling URL instead:

    python manage.py prepare_new_database --settings=config.settings.release

Nothing here runs during application startup or the Vercel build.
"""
from decouple import config
from django.core.exceptions import ImproperlyConfigured

from .base import *
from .db import database_config_from_url

_direct_url = config("POSTGRES_URL_NON_POOLING", default="").strip()
if not _direct_url:
    raise ImproperlyConfigured(
        "POSTGRES_URL_NON_POOLING is required for production database migrations."
    )

DATABASES = {
    "default": database_config_from_url(
        _direct_url,
        conn_max_age=config("DB_CONN_MAX_AGE", default=0, cast=int),
    )
}
