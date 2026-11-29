# Vercel migration notes

Prepared: 2026-11-29. No deployment or paid database has been created.

## Official guidance checked

- [Deploy a Django app on Vercel](https://vercel.com/docs/frameworks/full-stack/django) (last updated 2026-11-14): Vercel detects Django by locating `manage.py`, reads `DJANGO_SETTINGS_MODULE` and the `WSGI_APPLICATION` / `ASGI_APPLICATION` entrypoint, installs `requirements.txt`, and runs `collectstatic` automatically. Railway's `startCommand`, `PORT` and Gunicorn are not used.
- [Migrate a Python API from Railway to Vercel](https://vercel.com/kb/guide/migrate-a-python-api-from-railway-to-vercel) (last updated 2026-11-25): pin Python with `.python-version`; keep `runtime.txt` only for Railway; move migrations out of startup into a release step; use the pooled URL for requests and the direct/unpooled URL for migrations and restores.
- [Vercel request headers](https://vercel.com/docs/headers/request-headers): `x-forwarded-for`, `x-vercel-forwarded-for` and `x-real-ip` carry the client IP. Vercel overwrites `X-Forwarded-For` to prevent IP spoofing; `x-vercel-forwarded-for` is the variant that survives a proxy placed in front of Vercel.

**Result:** `api/index.py` and `vercel.json` are **not required** for this project. The existing `backend/config/wsgi.py` plus `WSGI_APPLICATION` are what Vercel reads. If auto-detection ever fails, the documented fallback is `tool.vercel.entrypoint` in `pyproject.toml` or a `functions` entry in `vercel.json`; neither was created preemptively.

## What changed in the repository

- `.python-version` = `3.12` for Vercel. `runtime.txt` and `railway.json` remain untouched for the old platform.
- `frontend/cloudflare/index.html`: the hard-coded Railway activity-beacon URL was replaced with a configurable base. Resolution order is `window.BAGELBAR_API_BASE`, then `<meta name="bagelbar-api-base" content="...">`, then same-origin. Empty value is correct when the static page and Django backend share a Vercel domain. Design and markup are otherwise unchanged.
- `backend/apps/monitoring/middleware.py`: `get_real_ip()` no longer trusts `CF-Connecting-IP` blindly.
  - `TRUST_VERCEL_PROXY=True` + Vercel's `x-vercel-id` marker allows `x-vercel-forwarded-for` / `x-forwarded-for` / `x-real-ip` (first valid IP).
  - `TRUST_CLOUDFLARE=True` + `CF-Ray` allows `CF-Connecting-IP`. Enable this only when the origin cannot be reached except through Cloudflare; otherwise the header is client-controlled.
  - Anything else falls back to `REMOTE_ADDR`.
  - Both flags default to `False` in `.env.example`.
- `backend/apps/accounts/management/commands/prepare_new_database.py`: idempotent release command for a **fresh** PostgreSQL database — migrate, load `catalog_initial.json` only if the catalog is empty, then run the existing `ensure_admin` (all three `DJANGO_SUPERUSER_*` values required, or pass `--skip-admin`).
- `backend/apps/accounts/management/commands/ensure_admin.py`: newly created deployment admins now also get `is_soc_admin=True`, so the SOC dashboard is reachable immediately after bootstrap.
- `.gitignore`: also excludes `.env.local`, `.env.*` (except `.env.example`), `.vercel/` and `*.dump`. `.env`, `.venv/` and `*.mmdb` were already excluded.
- Unit tests added for IP-header handling and database bootstrap helpers.

## Frontend beacon configuration

Default (frontend and backend on the same Vercel domain) needs no change:

```html
<meta name="bagelbar-api-base" content="">
```

If the static page is hosted on a different origin, set either:

```html
<meta name="bagelbar-api-base" content="https://api.example.com">
```

or, before the beacon script runs:

```html
<script>window.BAGELBAR_API_BASE = "https://api.example.com";</script>
```

The beacon posts to `<base>/api/v1/monitoring/activity/<action>/`.

## New PostgreSQL release step

Do **not** put this in Vercel's build or in application startup. Run it once in CI/a terminal against the new, empty database. Use the **direct/unpooled** connection string for schema work; the running app keeps using the pooled `DATABASE_URL`.

PowerShell:

```powershell
$env:DATABASE_URL = $env:DATABASE_URL_UNPOOLED
python manage.py prepare_new_database --settings=config.settings.production
```

POSIX:

```bash
DATABASE_URL="$DATABASE_URL_UNPOOLED" python manage.py prepare_new_database --settings=config.settings.production
```

Expected result: all migrations applied, `2` categories and `12` products seeded, and the configured superuser ready. Re-running is safe: the fixture is skipped once data exists and `ensure_admin` only fills in missing flags.

## Verification commands used

```powershell
$env:SECRET_KEY = "check-only-not-a-real-secret"
$env:DATABASE_URL = "postgres://user:pass@localhost:5432/bagelbarcheck"
$env:ALLOWED_HOSTS = "example.vercel.app"
$env:CORS_ALLOWED_ORIGINS = "https://example.vercel.app"

python manage.py check --settings=config.settings.development
python manage.py check --settings=config.settings.production
python manage.py makemigrations --check --dry-run --settings=config.settings.development

$env:DATABASE_URL = "sqlite:///:memory:"
python manage.py test --settings=config.settings.development
python manage.py prepare_new_database --skip-admin --settings=config.settings.development
```

Result: both Django system checks passed, `makemigrations --check` reported no changes, all 7 tests passed, and the full `prepare_new_database` rehearsal against an in-memory SQLite database applied migrations, loaded 2 categories / 12 products and created a superuser with SOC access. A first test run exposed that `ensure_admin` did not set `is_soc_admin` for newly created users; that was fixed and the rerun passed. No `.env` file was read and no external database was contacted during these checks.

## Required before an actual Vercel deployment (not done)

1. A Vercel account/team connected to the new private GitHub repository (`bagelbarnew`), with the project Root Directory at the repo root and Python 3.12 detected from `.python-version`.
2. A new PostgreSQL instance with a paid-capable plan (for example Neon via the Vercel Marketplace). Vercel supplies a pooled `DATABASE_URL` for the app and a direct `DATABASE_URL_UNPOOLED` for the release step.
3. Vercel Environment Variables: `DATABASE_URL` (pooled), `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `TRUST_VERCEL_PROXY=True`; `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` for the release step; optional `TRUST_CLOUDFLARE=True`, `GEOIP2_DB_PATH`, `GEOIP_ASN_DB_PATH`, `ABUSEIPDB_API_KEY`.
4. The release command above run against the direct URL **before** traffic is cut over.
5. Domain(s) added to Vercel and reflected in `ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS`. Beacon base stays empty if frontend and backend share the domain.
6. Optional: a GeoLite2 `.mmdb` file supplied at deployment time if city/ASN enrichment is wanted. It is intentionally not in Git; without it the SOC enrichment is simply inactive.
