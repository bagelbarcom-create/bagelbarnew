from .base import *
import dj_database_url
from decouple import config

DEBUG = False
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='').split(',')

_db_url = config('DATABASE_URL', default='')
if _db_url:
    _db = dj_database_url.parse(_db_url, conn_max_age=600)
    _db['OPTIONS'] = {'sslmode': 'require'}
    DATABASES = {'default': _db}

MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='').split(',')
CORS_ALLOW_CREDENTIALS = True

GEOIP_PATH = config('GEOIP_PATH', default=str(BASE_DIR / 'geoip'))
