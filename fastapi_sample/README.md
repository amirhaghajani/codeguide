# fastapi_sample

A small but realistic FastAPI project used to test CodeGuide, an AI code-understanding
tool. It models a tiny e-commerce backend with authentication, role-based access
control, and clear relationships between routers, dependencies, services, models,
and schemas — and no external infrastructure, Docker, or AI functionality.

## Project structure

```
fastapi_sample/
├── app/
│   ├── main.py                 # FastAPI app: table creation, router registration, admin seed
│   ├── database.py             # SQLAlchemy engine, session, and `get_db` dependency
│   ├── dependencies.py         # `get_current_user` and `get_current_admin` auth dependencies
│   ├── models.py               # SQLAlchemy models: User, Product, Order, OrderItem
│   ├── schemas.py              # Pydantic request/response schemas
│   ├── routers/                # Thin HTTP layer; each module delegates to a service
│   │   ├── auth.py             # POST /auth/register, POST /auth/login
│   │   ├── users.py            # GET /users/me, PUT /users/me, GET /users/{user_id}
│   │   ├── products.py          # public browsing + admin CRUD under /products
│   │   ├── orders.py            # POST /orders, GET /orders/me, GET /orders/{id}, cancel
│   │   └── admin.py            # GET /admin/stats, GET /admin/users, DELETE /admin/users/{id}
│   └── services/               # Business logic
│       ├── auth_service.py     # Password hashing and token issue/verification
│       ├── user_service.py     # User registration, profile updates, deactivation
│       ├── product_service.py  # Catalog CRUD, stock validation and reservation
│       ├── order_service.py   # Order creation; uses ProductService + UserService
│       └── admin_service.py    # Platform statistics built from the other services
├── requirements.txt
└── README.md
```

## How the layers relate

- **Routers** validate HTTP input via Pydantic schemas and delegate all business
  logic to services. They never query the database directly.
- **Dependencies** (`app/dependencies.py`) resolve the `Authorization: Bearer <token>`
  header into a `User` (`get_current_user`) and enforce admin privileges
  (`get_current_admin`). Routers use these to protect routes.
- **Services** own the business rules and share the same database session:
  - `OrderService` uses `ProductService.reserve_stock` to validate products,
    enforce stock, and get the unit price used to compute the order total, and
    `UserService.get_by_id` to verify the customer is active.
  - `AdminService.get_stats` composes counts from `UserService`,
    `ProductService`, and `OrderService.total_revenue`.
  - `AuthService` (auth_service.py) provides the hashing/token primitives used
    by the auth router, the users router (password updates), and the
    authentication dependencies.
- **Models** define the relationships: a `User` has many `Order`s; an `Order`
  has `OrderItem`s referencing a `Product` with the unit price charged.

## Access levels

| Routes | Access |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `GET /health` | Public |
| `GET /products`, `GET /products/{id}` | Public |
| `GET /users/me`, `PUT /users/me`, `GET /users/{user_id}` | Authenticated |
| `POST /orders`, `GET /orders/me`, `GET /orders/{order_id}`, `POST /orders/{order_id}/cancel` | Authenticated |
| `POST /products`, `PUT /products/{id}`, `DELETE /products/{id}` | Admin |
| `GET /admin/stats`, `GET /admin/users`, `DELETE /admin/users/{user_id}` | Admin |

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

A `smoke_test.py` script exercises the full API (registration, login, role
enforcement, product CRUD, ordering, stock, cancellation, admin stats) using
FastAPI's TestClient:

```bash
python smoke_test.py
```

### Example flow

```bash
# 1. Register a customer
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "jane@example.com", "full_name": "Jane Doe", "password": "jane-password-123"}'

# 2. Log in and copy the access_token
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "jane@example.com", "password": "jane-password-123"}'

# 3. (as admin) add a product
curl -X POST http://127.0.0.1:8000/products \
  -H "Authorization: Bearer <ADMIN_TOKEN>" -H "Content-Type: application/json" \
  -d '{"name": "Keyboard", "description": "Mechanical", "price": 49.99, "stock": 10}'

# 4. Place an order as the customer
curl -X POST http://127.0.0.1:8000/orders \
  -H "Authorization: Bearer <JANE_TOKEN>" -H "Content-Type: application/json" \
  -d '{"items": [{"product_id": 1, "quantity": 2}]}'
```

## Notes

- Authentication uses simple HMAC-signed tokens and SHA-256 password hashing —
  enough to model realistic dependency flows without external infrastructure.
  This is intentionally not production-grade security.
- Product deletion is a soft delete (`is_discontinued`), so historical orders
  keep referencing their products.
