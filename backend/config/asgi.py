"""
THE BAGEL BAR — ASGI configuration
"""
import os
import sys
from pathlib import Path

from django.core.asgi import get_asgi_application

# Vercel loads this file by path, so the repository root (rather than the
# backend directory) can be the only entry on sys.path. Django modules such
# as ``config.settings`` and ``apps.*`` live under backend/.
BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_asgi_application()



