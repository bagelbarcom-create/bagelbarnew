# THE BAGEL BAR — IMPLEMENTATION PLAN

**Version:** 1.0  
**Date:** 2026-11-25

---

## PHASE 1 — Project Audit ✅ COMPLETE

**Output:** `docs/PROJECT_AUDIT.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`

### What was found:
- Frontend: 871-line single HTML file, fully functional, deployed on Cloudflare Workers
- Backend: Does not exist — full build required
- 12 items in menu (6 Cafeteria + 6 Desserts), all hardcoded in JS
- WhatsApp order flow works; no server-side order storage

### What is needed:
- Complete Django project from scratch
- PostgreSQL database setup
- 8 Django apps: accounts, catalog, orders, delivery, monitoring, network_intel, threat_intel, soc

---

## PHASE 2 — Windows Development Environment Setup

**You must do this locally on your Windows machine.**

### Required installations:

```
1. Python 3.11 or 3.12
   Download: https://www.python.org/downloads/
   ✅ Check: python --version

2. pip (comes with Python)
   ✅ Check: pip --version

3. Git
   Download: https://git-scm.com/download/win
   ✅ Check: git --version

4. PostgreSQL 16
   Download: https://www.postgresql.org/download/windows/
   ✅ Check: psql --version
   Service must be running

5. VS Code (optional but recommended)
   Download: https://code.visualstudio.com/
```

### Setup commands (run in Windows CMD or PowerShell):

```cmd
cd C:\Projects
git clone <your-repo> bagel-bar-backend
cd bagel-bar-backend

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

### PostgreSQL setup:

```sql
-- Open psql as postgres user
CREATE DATABASE bagel_bar_db;
CREATE USER bagel_bar_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE bagel_bar_db TO bagel_bar_user;
```

### .env file (create in project root, never commit):

```env
SECRET_KEY=your-django-secret-key-here
DEBUG=True
DB_NAME=bagel_bar_db
DB_USER=bagel_bar_user
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
ADMIN_WA=994558400855
GEOIP2_DB_PATH=C:\geoip\GeoLite2-City.mmdb
ABUSEIPDB_API_KEY=your-key-here
ALLOWED_HOSTS=localhost,127.0.0.1
```

---

## PHASE 3 — Django Project Foundation

**Output:** Full Django project scaffold

### Commands:
```cmd
cd backend
django-admin startproject config .
python manage.py startapp accounts apps/accounts
python manage.py startapp catalog apps/catalog
python manage.py startapp orders apps/orders
python manage.py startapp delivery apps/delivery
python manage.py startapp monitoring apps/monitoring
python manage.py startapp network_intel apps/network_intel
python manage.py startapp threat_intel apps/threat_intel
python manage.py startapp soc apps/soc
```

### Verify:
```cmd
python manage.py check
✅ Expected: "System check identified no issues (0 silenced)."
```

---

## PHASE 4 — PostgreSQL Integration

**Output:** All models + initial migrations applied

### Commands:
```cmd
python manage.py makemigrations
python manage.py migrate
✅ Expected: All migrations applied successfully
```

### Verify DB connection:
```cmd
python manage.py dbshell
\dt
✅ Expected: Tables listed for all apps
```

---

## PHASE 5 — Business Backend

**Output:** Working REST APIs for catalog, orders, accounts

### Test commands:
```cmd
python manage.py runserver

# In another terminal:
curl http://localhost:8000/api/v1/catalog/products/
✅ Expected: JSON array of products

curl -X POST http://localhost:8000/api/v1/orders/ \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Test","customer_phone":"+994501234567","items":[{"product_id":1,"quantity":2}]}'
✅ Expected: 201 Created with order ID
```

### Seed initial data:
```cmd
python manage.py loaddata catalog_initial.json
✅ Expected: 2 categories, 12 products loaded
```

---

## PHASE 6 — Frontend Integration

**Output:** Frontend loads menu from API, submits orders to API

### Changes to bagel-bar.html:
- Replace `const MENU = {...}` with `fetch('/api/v1/catalog/products/')`
- Add `fetch('/api/v1/orders/', {method:'POST', body: orderData})` on WhatsApp step
- Keep WhatsApp as backup until API orders confirmed working

---

## PHASE 7 — Visitor Monitoring

**Output:** Every HTTP request logged to `monitoring_requestevent`

### Test:
```cmd
curl http://localhost:8000/
# Check DB:
python manage.py shell -c "from apps.monitoring.models import RequestEvent; print(RequestEvent.objects.count())"
✅ Expected: 1
```

---

## PHASE 8 — Network Intelligence

**Output:** GeoIP + ASN enrichment on visitor records

### GeoLite2 setup:
1. Register at https://dev.maxmind.com/geoip/geolite2-free-geolocation-data
2. Download `GeoLite2-City.mmdb`
3. Place in path set in `.env` as `GEOIP2_DB_PATH`

### Test:
```python
from apps.network_intel.services import enrich_ip
result = enrich_ip('8.8.8.8')
# Expected: {'country': 'US', 'asn': 'AS15169', 'isp': 'Google LLC'}
```

---

## PHASE 9 — Threat Intelligence

**Output:** IP reputation stored in `threat_intel_ipreputation`

### AbuseIPDB setup:
1. Register at https://www.abuseipdb.com/register
2. Get free API key
3. Add to `.env` as `ABUSEIPDB_API_KEY`

### Test:
```python
from apps.threat_intel.services import check_ip_reputation
result = check_ip_reputation('8.8.8.8')
# Expected: {'score': 0, 'is_malicious': False}
```

---

## PHASE 10 — SOC Dashboard

**Output:** Admin-only web dashboard at `/soc/`

### Setup:
```cmd
python manage.py createsuperuser
# username: soc_admin
# Mark is_soc_admin = True in admin panel
```

### Access:
```
http://localhost:8000/soc/
# Login required — only is_soc_admin users
```

---

## PHASE 11 — Testing

**Output:** All tests passing

### Run tests:
```cmd
python manage.py test apps.accounts apps.catalog apps.orders apps.monitoring apps.soc
✅ Expected: OK (N tests)
```

---

## PHASE 12 — Deployment Preparation

**Output:** `docs/DEPLOYMENT.md` with full instructions

### Checklist:
- [ ] `DEBUG=False` in production
- [ ] `ALLOWED_HOSTS` set to domain
- [ ] `SECRET_KEY` rotated for production
- [ ] PostgreSQL production database created
- [ ] Static files collected: `python manage.py collectstatic`
- [ ] Gunicorn configured: `gunicorn config.wsgi:application`
- [ ] Nginx/Cloudflare reverse proxy configured
- [ ] SSL certificate via Cloudflare
- [ ] Environment variables set on hosting server
- [ ] No `DEBUG=True`, no `ALLOWED_HOSTS=['*']` in production

---

## STATUS TRACKER

| Phase | Status | Blocker |
|-------|--------|---------|
| 1 — Project Audit | ✅ Done | — |
| 2 — Environment | 🔲 Needs local Windows setup | Python, PostgreSQL install |
| 3 — Django Foundation | 🔲 Ready to scaffold | Env setup first |
| 4 — PostgreSQL Models | 🔲 Ready to code | DB connection first |
| 5 — Business Backend | 🔲 Ready to code | Models first |
| 6 — Frontend Integration | 🔲 Ready to code | APIs first |
| 7 — Visitor Monitoring | 🔲 Ready to code | Django running |
| 8 — Network Intelligence | 🔲 Ready to code | GeoLite2 download |
| 9 — Threat Intelligence | 🔲 Ready to code | AbuseIPDB key |
| 10 — SOC Dashboard | 🔲 Ready to code | Monitoring data |
| 11 — Testing | 🔲 Ready | All phases done |
| 12 — Deployment | 🔲 Ready | Testing passed |
