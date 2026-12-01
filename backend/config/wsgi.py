"""
THE BAGEL BAR — WSGI configuration (Gunicorn entry point)
"""
import os
import sys
from pathlib import Path

from django.core.wsgi import get_wsgi_application

# Keep imports working when a host loads this file directly from its path.
BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_wsgi_application()
