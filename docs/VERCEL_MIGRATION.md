# Public release: Vercel + Supabase PostgreSQL

Prepared 2026-11-29. The existing design and static frontend are preserved. No deployment, account purchase or paid resource has been created.

## Official guidance checked

- [Deploy a Django app on Vercel](https://vercel.com/docs/frameworks/full-stack/django) (updated 2026-11-14): Vercel finds `manage.py`, reads `DJANGO_SETTINGS_MODULE` and the WSGI/ASGI entrypoint, installs `requirements.txt`, and runs `collectstatic` when `STATIC_ROOT` is set. Set `DJANGO_SETTINGS_MODULE=config.settings.production` in Vercel, otherwise `manage.py` falls back to development settings.
- [Supabase — Connect to your database](https://supabase.com/docs/guides/database/connecting-to-postgres): serverless functions should use the **shared pooler in transaction mode** (`POSTGRES_URL`, port 6543); migrations and restores must use the **direct connection** (`POSTGRES_URL_NON_POOLING`, port 5432). Set `sslmode=require`.
- [Supabase — Disabling prepared statements](https://supabase.com/kb/troubleshooting/disabling-prepared-statements-qL8lEL): the shared pooler in transaction mode does not support prepared statements.
- [Vercel Supabase marketplace](https://vercel.com/marketplace/supabase): the integration injects `POSTGRES_URL`, `POSTGRES_URL_NON_POOLING`, `POSTGRES_USER`, `POSTGRES_HOST`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE`, `SUPABASE_URL` and key variables.

**Result:** no `api/index.py` and no `vercel.json` were added. Vercel auto-detects `backend/manage.py` and `backend/config/wsgi.py`. The static storefront is served by a Django view at `/`, so the site, API, `/soc/` and `/admin/` share one public domain and the beacon can stay same-origin. If auto-detection ever fails, the documented fallback is `tool.vercel.entrypoint` in `pyproject.toml`; it was not added preemptively.

## Connection choices (important)

| Setting | Value |
|---|---|
| Application URL | `POSTGRES_URL` — Supabase shared **transaction pooler** (port 6543), injected by Vercel |
| Release URL | `POSTGRES_URL_NON_POOLING` — Supabase **direct** connection, used only by `config.settings.release` |
| Driver | `psycopg2-binary` (already pinned) — Django binds parameters client-side, so it never creates server-side prepared statements |
| Psycopg3 safeguard | `config/settings/db.py` sets `prepare_threshold=None` automatically if psycopg3 is ever installed |
| Transaction-pool safeguard | `DISABLE_SERVER_SIDE_CURSORS=True`, `CONN_HEALTH_CHECKS=True`, `CONN_MAX_AGE=0` |
| TLS | `sslmode=require` on every PostgreSQL connection |

No passwords, keys or connection strings are stored in the repository.

## What changed in the repository

- `config/settings/db.py`: one shared DATABASES builder for pooled, direct and SQLite (test) URLs.
- `config/settings/production.py`: reads `POSTGRES_URL` first, then generic `DATABASE_URL`; short-lived connections; CSRF trusted origins derived from CORS; `nosniff`, `same-origin` referrer policy, `DENY` framing and opt-in HSTS.
- `config/settings/release.py`: switches to the direct Supabase URL when `POSTGRES_URL_NON_POOLING` is present.
- `config/urls.py`: serves the unchanged `frontend/cloudflare/index.html` at `/`, plus `/privacy/`, `/api/status/` and `/healthz`.
- `backend/templates/privacy.html` and a small footer notice in the storefront: explains that IP, time, method, path, status and User-Agent are stored for security monitoring, and that payloads/passwords/query strings are not stored.
- `frontend/cloudflare/index.html`: beacon resolution is `window.BAGELBAR_API_BASE` → `<meta name="bagelbar-api-base">` → same-origin. Empty meta value is correct on Vercel; beacon URL becomes `<public-domain>/api/v1/monitoring/activity/<action>/`.
- `apps/monitoring/middleware.py`: `TRUST_VERCEL_PROXY=True` plus Vercel's `x-vercel-id` marker is required before using Vercel IP headers; Cloudflare needs its own opt-in plus `CF-Ray`; otherwise `REMOTE_ADDR`.
- `apps/accounts/management/commands/prepare_new_database.py`: migrate → seed `catalog_initial.json` (2 categories, 12 products) only when empty → `ensure_admin`. `ensure_admin` gives new admins `is_soc_admin=True`.
- `.env.example`: Supabase variable names, `DJANGO_SETTINGS_MODULE`, `DB_CONN_MAX_AGE`, `CSRF_TRUSTED_ORIGINS`.
- `.gitignore`: `.env*`, `.venv/`, `.vercel/`, `*.mmdb` and `*.dump` are excluded.

## Release step (run once, after the Supabase project exists)

Not in the build, not at startup:

```bash
python manage.py prepare_new_database --settings=config.settings.release
```

`release` settings use `POSTGRES_URL_NON_POOLING` automatically. Re-running is safe: the fixture is skipped once data exists, and the admin bootstrap only fills missing flags. Expected result: all migrations applied, 2 categories / 12 products, one superuser with SOC access.

## Verification performed locally

- Django `check` with development and production settings: no issues.
- `makemigrations --check --dry-run`: no changes detected.
- All 11 tests passed, including IP-header trust, database bootstrap, Supabase config builder and storefront/privacy routes.
- `check` also passed with `config.settings.release`.
- Full bootstrap rehearsal with `config.settings.release` against an in-memory SQLite direct URL: migrations, 2/12 seed and SOC admin created.
- Beacon script executed against a simulated public origin: it posted to `https://<domain>/api/v1/monitoring/activity/page-view/` and no Railway URL remained.
- No `.env` file was read and no external database was contacted.

## Environment variables to set in Vercel (names only)

Injected automatically by the Supabase integration: `POSTGRES_URL`, `POSTGRES_URL_NON_POOLING`, `POSTGRES_USER`, `POSTGRES_HOST`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE`, `SUPABASE_URL` and keys.

Set manually:

- `DJANGO_SETTINGS_MODULE=config.settings.production`
- `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
- `TRUST_VERCEL_PROXY=True`
- `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD` (release step only)
- Optional: `TRUST_CLOUDFLARE=True`, `GEOIP2_DB_PATH`, `GEOIP_ASN_DB_PATH`, `ABUSEIPDB_API_KEY`, `SECURE_HSTS_SECONDS`

## Screen-by-screen steps (do these yourself; ask before any paid choice)

### A. Supabase

1. Open <https://supabase.com/dashboard> → **New project**.
2. Name it `bagel-bar`, choose the region closest to your customers, set a database password you keep in your password manager, then **Create new project**.
   - If the shown plan is Free and that is acceptable for you, continue. If a paid plan is preselected, **stop and ask me before confirming**.
3. Wait until the project status is green.
4. Open **Project Settings → Database**. Under **Connection strings**, copy:
   - **Transaction pooler** URL (this becomes Vercel's `POSTGRES_URL`);
   - **Direct connection** URL (this becomes `POSTGRES_URL_NON_POOLING`).
   Do not paste these into chat, code or GitHub.

### B. Vercel

1. Open <https://vercel.com/new> → **Add New… → Project** → import the private repository `bagelbarnew` (do not rename or fork it).
2. Leave **Root Directory** as the repository root. Framework should be detected as Django/Python; Vercel finds `backend/manage.py`. Do **not** add `vercel.json` or `api/index.py`.
3. In **Environment Variables**, add the manual names listed above. For `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` use your final domain (e.g. `bagelbar.com` / `https://bagelbar.com`).
4. Install the Supabase integration: **Marketplace → Supabase → Install** (or `vc i supabase`), select the Supabase project from step A, and link this Vercel project so the `POSTGRES_*` variables are injected.
   - If a paid Vercel or Supabase plan is required, **stop and ask me before confirming**.
5. Click **Deploy**. Wait for the build to finish.
6. Open **Settings → Functions** only if you need to raise the function timeout; no change is required for normal traffic.
7. Release step: open the deployment's terminal (or use Vercel CLI locally with `vercel env pull`) and run `python manage.py prepare_new_database --settings=config.settings.release` once. This is the only command that writes schema/seed/admin.
8. Add your real domain under **Settings → Domains** and update the three host/CORS/CSRF variables with that exact domain, then redeploy.

### C. Verification after deployment

Give me the public domain when it is live (no secrets needed) and I will check:

- `/` — storefront loads, beacon calls `<domain>/api/v1/monitoring/activity/page-view/`
- `/healthz` — returns `ok`
- `/api/status/` — returns API status JSON
- `/soc/` — redirects to `/admin/login/`, and the seeded admin can see Visitors / Request Events grouped by IP
- `/admin/` — Django admin login and **Monitoring → Visitors / Request events**

Expected public URLs once a domain is attached: `https://<domain>/`, `https://<domain>/soc/`, `https://<domain>/admin/`. Until deployment happens these are not live and cannot be checked.
