# THE BAGEL BAR — SYSTEM ARCHITECTURE

**Version:** 1.0  
**Date:** 2026-11-25

---

## 1. TECHNOLOGY STACK

| Layer | Technology | Version |
|-------|-----------|---------|
| Backend Framework | Django | 5.1.x (LTS) |
| REST API | Django REST Framework | 3.15.x |
| Database | PostgreSQL | 16.x |
| CORS | django-cors-headers | 4.x |
| Config management | python-decouple | 3.8 |
| GeoIP | geoip2 | 4.x |
| HTTP requests | requests | 2.32.x |
| Production server | Gunicorn | 23.x |
| CDN / SSL / DNS | Cloudflare | — |
| Frontend | HTML + CSS + JS (single file) | — |

---

## 2. PROJECT DIRECTORY STRUCTURE

```
bagel-bar-backend/
│
├── backend/                        # Django root
│   ├── config/                     # Project configuration
│   │   ├── __init__.py
│   │   ├── settings/
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # Shared settings
│   │   │   ├── development.py      # Dev overrides
│   │   │   └── production.py       # Prod overrides
│   │   ├── urls.py                 # Root URL config
│   │   ├── wsgi.py
│   │   └── asgi.py
│   │
│   ├── apps/
│   │   ├── accounts/               # User management
│   │   │   ├── models.py           # CustomUser
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   ├── permissions.py
│   │   │   └── tests.py
│   │   │
│   │   ├── catalog/                # Products & categories
│   │   │   ├── models.py           # Category, Product
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   ├── admin.py
│   │   │   └── tests.py
│   │   │
│   │   ├── orders/                 # Order management
│   │   │   ├── models.py           # Order, OrderItem
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── tests.py
│   │   │
│   │   ├── delivery/               # Delivery management
│   │   │   ├── models.py           # DeliveryInfo
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   │
│   │   ├── monitoring/             # Visitor tracking
│   │   │   ├── models.py           # Visitor, VisitorSession, RequestEvent
│   │   │   ├── middleware.py       # Request capture middleware
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── tests.py
│   │   │
│   │   ├── network_intel/          # GeoIP + ASN enrichment
│   │   │   ├── models.py
│   │   │   ├── services.py         # GeoIP2 lookup logic
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   │
│   │   ├── threat_intel/           # IP reputation
│   │   │   ├── models.py           # IPReputation
│   │   │   ├── services.py         # AbuseIPDB / external API
│   │   │   ├── views.py
│   │   │   └── urls.py
│   │   │
│   │   └── soc/                    # SOC Dashboard
│   │       ├── views.py            # Admin-only dashboard views
│   │       ├── urls.py
│   │       ├── permissions.py      # IsSOCAdmin permission
│   │       └── tests.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   └── soc/
│   │       └── dashboard.html
│   │
│   ├── static/
│   │   └── frontend/
│   │       └── index.html          # Bagel BAR frontend (copied here)
│   │
│   └── manage.py
│
├── docs/
│   ├── PROJECT_AUDIT.md
│   ├── ARCHITECTURE.md
│   └── IMPLEMENTATION_PLAN.md
│
├── .env                            # Local secrets (NEVER commit)
├── .env.example                    # Template (safe to commit)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 3. DATABASE SCHEMA

### 3.1 Accounts App

```sql
-- CustomUser (extends AbstractUser)
CREATE TABLE accounts_user (
    id              BIGSERIAL PRIMARY KEY,
    username        VARCHAR(150) UNIQUE NOT NULL,
    email           VARCHAR(254) UNIQUE NOT NULL,
    phone           VARCHAR(20),
    is_soc_admin    BOOLEAN DEFAULT FALSE,
    date_joined     TIMESTAMPTZ DEFAULT NOW(),
    last_login      TIMESTAMPTZ
);
```

### 3.2 Catalog App

```sql
-- Category
CREATE TABLE catalog_category (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,
    order_index INTEGER DEFAULT 0
);

-- Product
CREATE TABLE catalog_product (
    id              SERIAL PRIMARY KEY,
    category_id     INTEGER REFERENCES catalog_category(id),
    name            VARCHAR(200) NOT NULL,
    slug            VARCHAR(200) UNIQUE NOT NULL,
    description     TEXT,
    price           NUMERIC(8,2) NOT NULL,
    emoji           VARCHAR(10),
    is_available    BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ON catalog_product(category_id);
CREATE INDEX ON catalog_product(is_available);
```

### 3.3 Orders App

```sql
-- Order
CREATE TABLE orders_order (
    id              BIGSERIAL PRIMARY KEY,
    customer_name   VARCHAR(200) NOT NULL,
    customer_phone  VARCHAR(20) NOT NULL,
    delivery_address TEXT,
    gps_lat         NUMERIC(10,7),
    gps_lng         NUMERIC(10,7),
    delivery_note   TEXT,
    total_price     NUMERIC(10,2) NOT NULL,
    status          VARCHAR(20) DEFAULT 'pending',
    -- status choices: pending, confirmed, preparing, ready, delivered, cancelled
    whatsapp_sent   BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- OrderItem
CREATE TABLE orders_orderitem (
    id          BIGSERIAL PRIMARY KEY,
    order_id    BIGINT REFERENCES orders_order(id) ON DELETE CASCADE,
    product_id  INTEGER REFERENCES catalog_product(id),
    product_name VARCHAR(200) NOT NULL,  -- snapshot at order time
    unit_price  NUMERIC(8,2) NOT NULL,  -- snapshot at order time
    quantity    INTEGER NOT NULL DEFAULT 1,
    notes       TEXT
);
CREATE INDEX ON orders_orderitem(order_id);
```

### 3.4 Monitoring App

```sql
-- Visitor
CREATE TABLE monitoring_visitor (
    id              BIGSERIAL PRIMARY KEY,
    ip_address      INET NOT NULL,
    first_seen      TIMESTAMPTZ DEFAULT NOW(),
    last_seen       TIMESTAMPTZ DEFAULT NOW(),
    request_count   INTEGER DEFAULT 1,
    country_code    CHAR(2),
    country_name    VARCHAR(100),
    region          VARCHAR(100),
    city            VARCHAR(100),
    asn             VARCHAR(20),
    isp             VARCHAR(200),
    is_enriched     BOOLEAN DEFAULT FALSE
);
CREATE INDEX ON monitoring_visitor(ip_address);
CREATE INDEX ON monitoring_visitor(country_code);
CREATE INDEX ON monitoring_visitor(asn);

-- RequestEvent
CREATE TABLE monitoring_requestevent (
    id              BIGSERIAL PRIMARY KEY,
    visitor_id      BIGINT REFERENCES monitoring_visitor(id),
    timestamp       TIMESTAMPTZ DEFAULT NOW(),
    method          VARCHAR(10),
    path            VARCHAR(500),
    status_code     SMALLINT,
    response_ms     INTEGER,
    cf_ray_id       VARCHAR(50),
    user_agent      TEXT,
    browser_name    VARCHAR(100),
    browser_version VARCHAR(50),
    os_name         VARCHAR(100)
);
CREATE INDEX ON monitoring_requestevent(visitor_id);
CREATE INDEX ON monitoring_requestevent(timestamp);
CREATE INDEX ON monitoring_requestevent(path);

-- IPReputation
CREATE TABLE threat_intel_ipreputation (
    id              SERIAL PRIMARY KEY,
    ip_address      INET UNIQUE NOT NULL,
    provider        VARCHAR(100),
    score           INTEGER,
    is_malicious    BOOLEAN,
    raw_result      JSONB,
    looked_up_at    TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 4. API ENDPOINTS

### 4.1 Catalog (Public)

| Method | Endpoint | Description |
|--------|---------|-------------|
| GET | `/api/v1/catalog/categories/` | List all categories |
| GET | `/api/v1/catalog/products/` | List all available products |
| GET | `/api/v1/catalog/products/?category=cafe` | Filter by category slug |
| GET | `/api/v1/catalog/products/{id}/` | Product detail |

### 4.2 Orders (Public — no auth required for guest orders)

| Method | Endpoint | Description |
|--------|---------|-------------|
| POST | `/api/v1/orders/` | Create order |
| GET | `/api/v1/orders/{id}/` | Order status (by ID + phone) |

### 4.3 Accounts (Auth)

| Method | Endpoint | Description |
|--------|---------|-------------|
| POST | `/api/v1/accounts/register/` | New user registration |
| POST | `/api/v1/accounts/login/` | Login (returns token) |
| POST | `/api/v1/accounts/logout/` | Logout |
| GET | `/api/v1/accounts/me/` | Current user profile |
| GET | `/api/v1/accounts/orders/` | User's order history |

### 4.4 SOC Dashboard (Admin-only)

| Method | Endpoint | Description |
|--------|---------|-------------|
| GET | `/api/v1/soc/visitors/` | Visitor list with filtering |
| GET | `/api/v1/soc/visitors/{id}/` | Visitor profile + request history |
| GET | `/api/v1/soc/stats/` | Aggregate stats |
| GET | `/api/v1/soc/requests/` | Recent request events |
| GET | `/api/v1/soc/geo/` | Geographic distribution |
| GET | `/api/v1/soc/asn/` | ASN statistics |
| GET | `/api/v1/soc/reputation/{ip}/` | IP reputation lookup |

---

## 5. REQUEST FLOW

```
Browser → Cloudflare (CDN/SSL) → Server (Gunicorn)
                                        │
                                   MonitoringMiddleware
                                   (captures IP, path, UA)
                                        │
                                   Django URL router
                                        │
                          ┌─────────────┴───────────────┐
                     API views                    Static frontend
                     (DRF)                        (index.html)
                          │
                    PostgreSQL
```

---

## 6. SECURITY DESIGN

| Concern | Solution |
|---------|---------|
| Secrets management | `.env` file + `python-decouple`, never in code |
| IP identification | Use `CF-Connecting-IP` header only (Cloudflare trusted) |
| Auth tokens | DRF TokenAuthentication, stored in DB |
| SOC access | Custom `IsSOCAdmin` permission class |
| CORS | `django-cors-headers` whitelist |
| SQL injection | Django ORM (parameterized queries) |
| XSS | Django template auto-escaping |
| CSRF | Django CSRF middleware for browser sessions |
| Payment data | Never stored (WhatsApp-only flow) |
| PII minimization | No cookies, auth headers, or POST bodies logged |
