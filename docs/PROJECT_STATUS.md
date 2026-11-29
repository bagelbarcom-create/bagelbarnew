# The Bagel BAR — Project Status

Updated: 2026-11-29

## Current layout

- The Django REST backend is in `backend/`; PostgreSQL is configured through `DATABASE_URL` in production.
- The customer-facing site was previously deployed separately to Cloudflare Workers. Its HTML source is not present in this checkout, so frontend design and integration were left untouched.
- Admin and visitor monitoring are served by Django at `/admin/` and `/soc/`.
- Existing business apps are `accounts`, `catalog`, `orders`, `delivery`, `monitoring`, `network_intel`, `threat_intel`, and `soc`.

## Visitor monitoring

- One visitor row represents one IP. Migration `0002_one_visitor_per_ip` adds missing monitoring columns, corrects the country code length, merges duplicate IP rows while reattaching request history, repairs request counts where events exist, then enforces IP uniqueness.
- The SOC landing page presents IP addresses as folder cards. Opening a card shows network details, first/last seen, reputation status, top endpoints, and the complete paginated request history.
- Request events save path without query string, method, response status/time, Cloudflare ray ID, user agent, basic browser/version, and basic OS. The middleware does not save cookies, credentials, request bodies, or query strings.
- City/country requires a MaxMind City database. ASN/ISP requires a MaxMind ASN database. These files are optional and must be mounted or provided by a deployment volume; they are not committed.
- AbuseIPDB enrichment remains optional and requires `ABUSEIPDB_API_KEY`.
- Source IP uses `CF-Connecting-IP` when valid, otherwise the socket peer. Production traffic should reach the app through the intended Cloudflare proxy if that header is used for source attribution.

## Deployment behavior

Railway's start command now runs, in order:

1. Database migrations.
2. Idempotent admin bootstrap.
3. Static collection for Django admin CSS.
4. Gunicorn.

`/healthz` checks that the database connection is available. The backend root now returns a small API status response because the frontend template was not present in this backend checkout.

Set these Railway variables before deploying:

- `DATABASE_URL`: Railway PostgreSQL connection string.
- `SECRET_KEY`: a production Django secret.
- `ALLOWED_HOSTS`: Railway backend host and any other backend domains, comma-separated.
- `CORS_ALLOWED_ORIGINS`: exact Cloudflare frontend origin(s), comma-separated.
- `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD`: set together when the deployment should create the admin. Django admin login uses the email address because `CustomUser.USERNAME_FIELD = "email"`.
- Optional: `GEOIP2_DB_PATH` or `GEOIP_PATH`, `GEOIP_ASN_DB_PATH`, `ABUSEIPDB_API_KEY`.

The bootstrap command creates the configured admin only if it is missing. It does not print or reset the password on each deployment.

## Current verified state

- Django system check passed with development settings.
- Model and migration state matched after adding monitoring migration 0002.
- SOC templates loaded successfully and the IP detail URL resolves for IPv6.
- Railway JSON parsed successfully; Python syntax compilation and Git whitespace checks passed.
- The local virtual environment lacked the already-pinned `dj-database-url==2.1.0`; it was installed locally to complete the Django checks.
- No production migration or deployment has been run from this work session.

## Remaining handoff items

- Confirm Railway variables and inspect the latest deployment logs after pushing the prepared changes.
- Confirm the new monitoring migration applied successfully on Railway's PostgreSQL.
- Confirm the current Cloudflare frontend origin and add it to CORS variables if needed.
- Provide the MaxMind files or configure their mounted paths if GeoIP/ASN/ISP details are required.
- The customer-facing frontend source is absent from this checkout and remains a separate Cloudflare deployment.
