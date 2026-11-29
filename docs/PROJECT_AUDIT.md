# THE BAGEL BAR — PROJECT AUDIT

**Audit Date:** 2026-11-25  
**Auditor:** Senior Django Backend Engineer (AI-assisted)  
**Project:** The Bagel BAR — Coffee & Dessert Shop Web Application

---

## 1. EXISTING PROJECT STATE

### 1.1 Frontend (Completed)

| File | Size | Status |
|------|------|--------|
| `bagel-bar.html` | ~871 lines | ✅ Complete, production-ready |
| `bagel-bar-site.zip` | — | ✅ Cloudflare deployment package |

**Deployment:** Live at `thebagelbar.me327190.workers.dev` (Cloudflare Workers)

### 1.2 Frontend Features Inventory

| Feature | Implementation | Status |
|---------|---------------|--------|
| Landing page / Hero section | Full-screen responsive background | ✅ |
| WiFi info card | Static display | ✅ |
| Social links card (Instagram) | External links | ✅ |
| Menu — Cafeteria category | 6 items with emoji, name, desc, price | ✅ |
| Menu — Desserts category | 6 items with emoji, name, desc, price | ✅ |
| Shopping cart | JS state object, qty management | ✅ |
| Product notes per item | Per-item text input | ✅ |
| Step 1: Menu selection | Category tabs, quantity selector | ✅ |
| Step 2: Cart & notes | Item review, notes input | ✅ |
| Step 3: Customer info | Name, phone, address fields | ✅ |
| Step 4: GPS location | HTTPS-only geolocation API | ✅ |
| Step 5: Order confirmation | WhatsApp message dispatch | ✅ |
| WhatsApp integration | wa.me API with pre-filled message | ✅ |
| Responsive design | Mobile + Desktop layouts | ✅ |
| Base64 embedded assets | Logo, mobile bg, desktop bg | ✅ |

### 1.3 Backend (Not Yet Implemented)

Currently there is **no backend**. The project is a **pure static single-page HTML** application. All data is hardcoded in JavaScript constants within the HTML file.

```
Current data storage: NONE (browser memory only)
Order persistence: NONE (WhatsApp only)
User accounts: NONE
Admin interface: NONE
Analytics: NONE
```

### 1.4 Existing Dependencies File

`requirements.txt` (found in attachments — was pre-prepared):
```
django==6.1.3
djangorestframework==3.18.3
django-cors-headers==4.7.0
psycopg2-binary==2.9.10
python-decouple==3.8
geoip2==4.8.1
requests==2.32.3
gunicorn==23.0.0
```

**Note:** `django==6.1.3` — verify this version exists; Django's latest stable is 5.x as of 2025. Version will be validated during environment setup.

---

## 2. SECURITY AUDIT

### 2.1 Frontend Security Issues

| Issue | Severity | Location |
|-------|----------|---------|
| Admin WhatsApp number hardcoded in JS | LOW | `CFG.ADMIN_WA = "994558400855"` |
| No input sanitization before WhatsApp message | LOW | `buildOrderText()` function |
| GPS coordinates sent via WhatsApp (not stored) | ACCEPTABLE | By design |

### 2.2 Planned Backend Security Requirements

- [ ] No secrets in source code (use `.env` / environment variables)
- [ ] No payment card storage
- [ ] Trust only Cloudflare `CF-Connecting-IP` header, not `X-Forwarded-For`
- [ ] No storage of: passwords in plaintext, tokens, cookies, auth headers
- [ ] SOC Dashboard requires authentication — admin-only access
- [ ] All API endpoints require appropriate permissions

---

## 3. WHAT NEEDS TO BE BUILT

### Phase 2: Environment Setup
- Python virtual environment (`.venv`)
- PostgreSQL database: `bagel_bar_db`
- Django project initialization
- All dependency installations

### Phase 3: Django Project Foundation
- Project: `config/` (settings, urls, wsgi, asgi)
- Apps: `accounts`, `catalog`, `orders`, `delivery`, `monitoring`, `network_intel`, `threat_intel`, `soc`

### Phase 4: Database Models
- `CustomUser` (extends AbstractUser)
- `Category`, `Product`
- `Order`, `OrderItem`
- `Visitor`, `VisitorSession`, `RequestEvent`
- `IPReputation`

### Phase 5: Business Backend APIs
- `/api/v1/accounts/` — register, login, logout, profile
- `/api/v1/catalog/` — products, categories
- `/api/v1/orders/` — create, list, detail, status

### Phase 6: Frontend Integration
- Replace hardcoded `MENU` constant with API call to `/api/v1/catalog/products/`
- Connect checkout to `/api/v1/orders/create/`
- Keep WhatsApp fallback until API orders are tested

### Phase 7: Visitor Monitoring
- Middleware to capture request metadata
- Store: IP, country, ASN, browser, OS, path, status code, response time

### Phase 8: Network Intelligence
- GeoIP2 enrichment (MaxMind GeoLite2 or ipinfo.io)
- ASN lookup integration

### Phase 9: Threat Intelligence
- IP reputation lookup (AbuseIPDB or similar)
- Results stored in `IPReputation` model

### Phase 10: SOC Dashboard
- Admin-only authenticated dashboard
- Visitor analytics, geographic distribution, request history

### Phase 11: Testing
- Unit tests for all API endpoints
- Integration tests for order flow
- Security tests for SOC access control

### Phase 12: Deployment Docs
- Gunicorn + Nginx setup
- PostgreSQL production configuration
- Cloudflare DNS + reverse proxy setup
- Environment variables documentation

---

## 4. MISSING COMPONENTS (BLOCKERS)

| Component | Required For | Action |
|-----------|-------------|--------|
| PostgreSQL server | Database | Install locally (Windows) |
| Python 3.11+ | Django | Verify/Install |
| MaxMind GeoLite2 DB | GeoIP | Download (free account) |
| AbuseIPDB API key | Threat Intel | Register (free tier) |

---

## 5. AUDIT VERDICT

| Area | Status |
|------|--------|
| Frontend | ✅ Complete, deploy-ready |
| Backend | ❌ Does not exist — full build required |
| Database | ❌ Not configured |
| Auth system | ❌ Not implemented |
| Monitoring | ❌ Not implemented |
| Tests | ❌ Not written |
| Deployment docs | ❌ Not prepared |

**Conclusion:** The project is a solid static frontend that needs a complete Django + PostgreSQL backend built from scratch. The frontend code is well-structured and can be connected to APIs with minimal changes.
