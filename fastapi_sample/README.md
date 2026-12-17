# fastapi_sample

A small but realistic FastAPI project used to test CodeGuide, an AI code-understanding
tool. It models a tiny e-commerce backend exposed as a **developer-facing public
API**: external developers use the products and orders endpoints in their own
projects, authenticating with an API key issued by the platform. It has
authentication, role-based access control, and clear relationships between
routers, dependencies, services, models, and schemas — and no external
infrastructure, Docker, or AI functionality.

## Project structure

```
fastapi_sample/
├── app/
│   ├── main.py                 # FastAPI app: table creation, router registration, admin seed
│   ├── database.py             # SQLAlchemy engine, session, and `get_db` dependency
│   ├── dependencies.py         # get_current_user / get_current_admin (login) and
│   │                           # get_api_user (X-API-Key) auth dependencies
│   ├── models.py               # SQLAlchemy models: User, Product, Order, OrderItem
│   ├── schemas.py              # Pydantic request/response schemas
│   ├── routers/                # Thin HTTP layer; each module delegates to a service
│   │   ├── auth.py             # POST /auth/register, POST /auth/login (interactive users)
│   │   ├── users.py             # GET /users/me, PUT /users/me, GET /users/{user_id}
│   │   ├── products.py          # Public /v1/products read-only catalog
│   │   ├── orders.py            # Public /v1/orders API (X-API-Key required)
│   │   └── admin.py            # Back office: /admin/products, API keys, stats, users, orders
│   └── services/               # Business logic
│       ├── auth_service.py     # Password hashing, login tokens, API key generation
│       ├── user_service.py     # Registration, profiles, API key issue/revoke/lookup
│       ├── product_service.py  # Catalog CRUD, stock validation and reservation
│       ├── order_service.py   # Order creation; uses ProductService + UserService
│       └── admin_service.py    # Platform statistics built from the other services
├── smoke_test.py
├── requirements.txt
└── README.md
```

## How the layers relate

- **Routers** validate HTTP input via Pydantic schemas and delegate all business
  logic to services. They never query the database directly.
- **Dependencies** (`app/dependencies.py`) are the security boundary:
  - `get_current_user` resolves an `Authorization: Bearer <token>` header
    (interactive login sessions).
  - `get_api_user` resolves an `X-API-Key` header to a developer account —
    this is how external integrations authenticate to the public `/v1` API.
  - `get_current_admin` requires the caller to be a platform admin.
- **Services** own the business rules and share the same database session:
  - `OrderService` uses `ProductService.reserve_stock` to validate products,
    enforce stock, and get the unit price used to compute the order total, and
    `UserService.get_by_id` to verify the customer is active. Orders carry a
    `created_via` field (`"password"` or `"api"`) recording the channel.
  - `UserService.issue_api_key` / `revoke_api_key` / `get_by_api_key` manage
    developer credentials; keys are stored as prefix + hash, plaintext shown once.
  - `AdminService.get_stats` composes counts from `UserService`,
    `ProductService`, and `OrderService.total_revenue`.
  - `AuthService` (auth_service.py) provides the hashing, token, and API-key
    primitives used by the routers, services, and dependencies.
- **Models** define the relationships: a `User` has many `Order`s; an `Order`
  has `OrderItem`s referencing a `Product` with the unit price charged.

## API surfaces

The project deliberately separates two audiences:

- **Public developer API** (versioned under `/v1`): `GET /v1/products`,
  `GET /v1/products/{id}`, and all `/v1/orders` routes. External developers
  send their API key in the `X-API-Key` header on every request.
- **Platform surface** (not part of the public contract): interactive auth and
  profile routes (`/auth/*`, `/users/*`) and the admin back office (`/admin/*`).

| Routes | Access |
|---|---|
| `GET /health`, `GET /v1/products`, `GET /v1/products/{id}` | Public |
| `POST /v1/orders`, `GET /v1/orders/me`, `GET /v1/orders/{order_id}`, `POST /v1/orders/{order_id}/cancel` | API key (`X-API-Key`) |
| `POST /auth/register`, `POST /auth/login` | Public (interactive users) |
| `GET /users/me`, `PUT /users/me`, `GET /users/{user_id}` | Login token (Bearer) |
| `POST /admin/products`, `PUT /admin/products/{id}`, `DELETE /admin/products/{id}` | Admin |
| `POST/DELETE /admin/users/{user_id}/api-key` | Admin |
| `GET /admin/stats`, `GET /admin/users`, `GET /admin/orders`, `DELETE /admin/users/{user_id}` | Admin |

## Running

```bash
cd fastapi_sample

# Create a virtual environment (Python 3.12)
py -3.12 -m venv .venv

# Activate it
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# Install dependencies and run
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The SQLite database (`fastapi_sample.db`) is created automatically on startup,
together with a default admin account:

- email: `admin@example.com`
- password: `admin-password-123`

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

A `smoke_test.py` script exercises the full API (registration, login, admin
catalog management, API key issuance/rotation/revocation, ordering via the
public API, stock enforcement, cancellation, admin stats) using FastAPI's
TestClient:

```bash
python smoke_test.py
```

### Integration guide (for external developers)

1. **Get an API key.** The platform owner creates your account and issues a key
   via the admin back office. The key looks like `dev_<prefix>_<secret>` and is
   shown only once — store it securely.
2. **Send it on every request** in the `X-API-Key` header:

```bash
# Browse the catalog (no key needed)
curl http://127.0.0.1:8000/v1/products

# Place an order with your key
curl -X POST http://127.0.0.1:8000/v1/orders \
  -H "X-API-Key: dev_xxxxxxxx_yyyyyyyy..." -H "Content-Type: application/json" \
  -d '{"items": [{"product_id": 1, "quantity": 2}]}'

# Check your order history
curl http://127.0.0.1:8000/v1/orders/me -H "X-API-Key: dev_xxxxxxxx_yyyyyyyy..."
```

Key rotation invalidates the old key immediately; deactivating your account
blocks the key entirely.

### Example platform-owner flow

```bash
# 1. (as the seeded admin) add a product to the catalog
ADMIN_TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin-password-123"}' | jq -r .access_token)

curl -X POST http://127.0.0.1:8000/admin/products \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "Keyboard", "description": "Mechanical", "price": 49.99, "stock": 10}'

# 2. Issue an API key for a developer account (user_id 2)
curl -X POST http://127.0.0.1:8000/admin/users/2/api-key \
  -H "Authorization: Bearer $ADMIN_TOKEN"
# -> {"api_key": "dev_...", "user_id": 2, "email": "dev@acme.example"}
```

## Notes

- Authentication uses simple HMAC-signed tokens, SHA-256 password hashing, and
  hashed API keys — enough to model realistic dependency flows without external
  infrastructure. This is intentionally not production-grade security.
- Product deletion is a soft delete (`is_discontinued`), so historical orders
  keep referencing their products.
- The database schema changed (API key columns on `User`, `created_via` on
  `Order`); delete `fastapi_sample.db` to recreate it on startup.
