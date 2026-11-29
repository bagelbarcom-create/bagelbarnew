# The Bagel BAR — Project Status

Updated: 2026-11-29

## Vercel preparation

See `docs/VERCEL_MIGRATION.md` for the Vercel Django + Supabase PostgreSQL setup: pooled `POSTGRES_URL` for the app, direct `POSTGRES_URL_NON_POOLING` for the release command, same-origin storefront/beacon, proxy-IP header hardening, privacy notice and the fresh-database release command. Railway configuration remains in place until cutover; no Vercel deployment or Supabase project has been created.

## Current layout

- Django REST backend is in `backend/`; production PostgreSQL is configured through `DATABASE_URL`.
- The current Cloudflare frontend source supplied by the user is preserved in `frontend/cloudflare/index.html` and `frontend/cloudflare/_headers`.
- The current frontend has no backend API calls. The prepared Cloudflare package adds a small beacon for visits and selected cart/checkout actions without changing the design.
- Admin and visitor monitoring are served by Django at `/admin/` and `/soc/`.
- Existing business apps: `accounts`, `catalog`, `orders`, `delivery`, `monitoring`, `network_intel`, `threat_intel`, and `soc`.

## Visitor monitoring behavior

- One visitor row represents one public IP. Migration `0002_one_visitor_per_ip` adds missing monitoring columns, corrects the country code length, merges duplicate IP rows while reattaching request history, repairs request counts from events, then enforces IP uniqueness.
- The SOC landing page presents IP addresses as folder cards. Opening a card shows first/last seen, GeoIP/ASN/ISP when configured, reputation status, top endpoints, and all paginated request history. Dashboard and detail pages refresh every 15 seconds; admin/SOC page views are excluded from visitor capture.
- Each browser visit from the Cloudflare site sends a `page-view` beacon to the Django backend. Menu category changes, cart updates, checkout step attempts, and the WhatsApp order button are also logged as event paths.
- Every Django request is recorded with path (without query string), method, response status/time, Cloudflare ray ID, user agent, basic browser/version, and basic OS. No cookies, credentials, request body, customer name/phone/address, or query strings are sent by the beacon.
- Devices behind the same NAT/public IP appear in the same IP folder. Basic browser and OS details help distinguish their request events; this does not identify a device uniquely and does not use device fingerprinting.
- City/country requires a MaxMind City database. ASN/ISP requires a MaxMind ASN database. These files are optional and must be mounted by deployment; they are not committed.
- AbuseIPDB enrichment is optional and requires `ABUSEIPDB_API_KEY`.

## Deployment behavior

Railway's start command runs, in order: migrations, idempotent admin bootstrap, static collection for Django admin CSS, then Gunicorn. `/healthz` checks the database connection. Backend root returns API status because the customer frontend is separate.

Required Railway variables:

- `DATABASE_URL`: Railway PostgreSQL connection string.
- `SECRET_KEY`: production Django secret.
- `ALLOWED_HOSTS`: backend public host(s), comma-separated.
- `CORS_ALLOWED_ORIGINS`: exact Cloudflare frontend origin(s), comma-separated.
- `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD`: set together if a missing admin should be created. Login uses email as the username.
- Optional: `GEOIP2_DB_PATH` or `GEOIP_PATH`, `GEOIP_ASN_DB_PATH`, and `ABUSEIPDB_API_KEY`.

The admin bootstrap creates the configured account only if missing. It does not print or reset the password on each deployment.

## Verification and remaining handoff

- Django system checks passed in development and simulated production settings.
- Model/migration state matches; SOC templates and IPv6 detail URLs load.
- Python syntax and the Railway JSON are valid. Static collection dry-run passed.
- The updated Cloudflare package is prepared at `outputs/bagel-bar-monitoring-v7.zip`; it has not been published.
- Backend fixes are committed locally. No production migration/deployment has run.
- The GitHub push was rejected by the automatic approval reviewer because it would send local commits to the remote and trigger a production migration. Explicit approval is needed to push/deploy.
- After deployment, check Railway logs and visit the Cloudflare page from a phone; the visit should appear under the public IP in `/soc/`.
