# fastapi_sample API Guide

How to call the `C:\p\codeguide\fastapi_sample` API, with endpoints, payloads,
response bodies, error codes and ready-to-run cURL examples.

The project is a small e-commerce backend with two surfaces:

- **Public developer API** (`/v1/...`): read the product catalog and place
  orders. Orders require a developer API key (`X-API-Key`).
- **Platform API** (`/auth`, `/users`, `/admin`): interactive login accounts and
  the admin back office. Admin routes require an admin bearer token.

## Base URL

Start the server from the project folder:

```
cd C:\p\codeguide\fastapi_sample
.venv\Scripts\python -m uvicorn app.main:app --reload
```

- Base URL: `http://127.0.0.1:8000`
- Interactive docs: `http://127.0.0.1:8000/docs`
- Database: SQLite file `fastapi_sample.db`, created automatically.
- Seeded admin account: `admin@example.com` / `admin-password-123`.

## Authentication

### 1. Bearer token (interactive users and admins)

Obtain with `POST /auth/login`, then send:

```
Authorization: Bearer <access_token>
```

The token is `sample_token-<user_id>-<signature>`. It is stateless, has no
expiry, and is invalidated only by changing the signing secret (it is a sample,
not production-grade security).

### 2. API key (public `/v1/orders` endpoints)

An admin provisions a key with `POST /admin/users/{user_id}/api-key`. The key
looks like `dev_<prefix>_<secret>` and is shown **once**. Send it on every call:

```
X-API-Key: dev_1a2b3c4d_<64 hex characters>
```

Only a hash is stored, so a lost key must be rotated (issuing a new key replaces
the old one immediately). Deactivated users get `401 Invalid API key`.

Product browsing (`GET /v1/products`, `GET /v1/products/{id}`) needs no auth.

## Endpoint summary

| Method | Path | Auth | Success |
|---|---|---|---|
| GET | `/health` | none | 200 |
| POST | `/auth/register` | none | 201 |
| POST | `/auth/login` | none | 200 |
| GET | `/users/me` | Bearer | 200 |
| PUT | `/users/me` | Bearer | 200 |
| GET | `/users/{user_id}` | Bearer | 200 |
| GET | `/v1/products` | none | 200 |
| GET | `/v1/products/{product_id}` | none | 200 |
| POST | `/v1/orders` | X-API-Key | 201 |
| GET | `/v1/orders/me` | X-API-Key | 200 |
| GET | `/v1/orders/{order_id}` | X-API-Key | 200 |
| POST | `/v1/orders/{order_id}/cancel` | X-API-Key | 200 |
| POST | `/admin/products` | Admin | 201 |
| PUT | `/admin/products/{product_id}` | Admin | 200 |
| DELETE | `/admin/products/{product_id}` | Admin | 200 |
| POST | `/admin/users/{user_id}/api-key` | Admin | 200 |
| DELETE | `/admin/users/{user_id}/api-key` | Admin | 200 |
| GET | `/admin/stats` | Admin | 200 |
| GET | `/admin/users` | Admin | 200 |
| GET | `/admin/orders` | Admin | 200 |
| DELETE | `/admin/users/{user_id}` | Admin | 200 |

`Admin` means `Authorization: Bearer <token>` of a user with `is_admin: true`.

## Response shapes

### UserOut

```json
{
  "id": 1,
  "email": "admin@example.com",
  "full_name": "Site Admin",
  "is_admin": true,
  "is_active": true,
  "created_at": "2026-12-17T09:00:00"
}
```

### Token

```json
{"access_token": "sample_token-1-9f2c...", "token_type": "bearer"}
```

### ProductOut

```json
{
  "id": 1,
  "name": "Keyboard",
  "description": "Mechanical",
  "price": 49.99,
  "stock": 10,
  "is_discontinued": false
}
```

### OrderOut

```json
{
  "id": 1,
  "customer_id": 2,
  "status": "pending",
  "created_via": "api",
  "total": 99.98,
  "created_at": "2026-12-17T09:10:00",
  "items": [
    {"product_id": 1, "product_name": "Keyboard", "quantity": 2, "unit_price": 49.99}
  ]
}
```

- `status` is `pending` or `cancelled`.
- `created_via` is `api` for API-key orders and `password` for interactive ones.
- `total` is computed server-side as sum of `unit_price * quantity` using the
  product price at order time.

### APIKeyOut

```json
{"api_key": "dev_1a2b3c4d_<64 hex>", "user_id": 2, "email": "dev@acme.example"}
```

### AdminStats

```json
{"total_users": 3, "total_products": 5, "total_orders": 4, "revenue": 249.95}
```

`revenue` sums all orders whose status is not `cancelled`.

### Errors

Application errors return a JSON object:

```json
{"detail": "Product 99 not found"}
```

Validation errors return `422` with a `detail` list of field-level errors.

| Status | Meaning in this API |
|---|---|
| 400 | Bad order: product not found or discontinued, insufficient stock, empty/zero total |
| 401 | Missing or invalid `Authorization` header, missing or invalid `X-API-Key`, wrong login credentials |
| 403 | Inactive account, non-admin calling `/admin/*` |
| 404 | Unknown user, product or order (also used for orders owned by someone else) |
| 409 | Email already registered |
| 422 | Request body failed validation |

## 1. Health

```
GET /health
```

```bash
curl http://127.0.0.1:8000/health
```

Response `200`: `{"status": "ok"}`

## 2. Authentication and profile

### Register

```
POST /auth/register
```

Body: `email` (valid email), `full_name` (1-100 chars), `password` (min 8).

```bash
curl -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d "{\"email\":\"dev@acme.example\",\"full_name\":\"Dev Acme\",\"password\":\"secret123\"}"
```

- `201` returns `UserOut`.
- `409` if the email is already registered.
- `422` for invalid email, short password, or empty name.

### Login

```
POST /auth/login
```

```bash
curl -X POST http://127.0.0.1:8000/auth/login -H "Content-Type: application/json" -d "{\"email\":\"admin@example.com\",\"password\":\"admin-password-123\"}"
```

- `200` returns `Token`.
- `401 Invalid email or password`.
- `403 User account is inactive`.

### Current profile

```bash
curl http://127.0.0.1:8000/users/me -H "Authorization: Bearer $TOKEN"
```

### Update profile

`PUT /users/me` accepts either or both of `full_name` and `password`.

```bash
curl -X PUT http://127.0.0.1:8000/users/me -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d "{\"full_name\":\"New Name\",\"password\":\"newsecret123\"}"
```

### View another user

```bash
curl http://127.0.0.1:8000/users/2 -H "Authorization: Bearer $TOKEN"
```

`404` when the user does not exist.

## 3. Public catalog

### List products

```
GET /v1/products?name=<optional filter>
```

Returns active (non-discontinued) products sorted by name. `name` is a
case-insensitive substring match.

```bash
curl "http://127.0.0.1:8000/v1/products"
curl "http://127.0.0.1:8000/v1/products?name=key"
```

### Get one product

```bash
curl http://127.0.0.1:8000/v1/products/1
```

`404 Product 1 not found` also covers discontinued products.

## 4. Public orders (API key required)

### Create an order

```
POST /v1/orders
X-API-Key: <key>
```

Body:

```json
{"items": [{"product_id": 1, "quantity": 2}]}
```

- `items` must have at least one entry.
- `quantity` defaults to `1` and must be at least `1`.
- Stock is checked and deducted at creation. Unit price is the current product
  price; the order total is calculated by the server.
- The order belongs to the API key's account. `created_via` is `"api"`.

```bash
curl -X POST http://127.0.0.1:8000/v1/orders -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" -d "{\"items\":[{\"product_id\":1,\"quantity\":2}]}"
```

- `201` returns `OrderOut` with `status: "pending"`.
- `400` when a product is unknown/discontinued, stock is insufficient
  (`Product 1 has only 3 in stock`), or the total is not positive.
- `401` when the key is missing (`Missing X-API-Key header`) or wrong
  (`Invalid API key`).
- `403` when the key's account is inactive.

If a later item fails, the whole order is rolled back and no stock is kept.

### List my orders

```bash
curl http://127.0.0.1:8000/v1/orders/me -H "X-API-Key: $API_KEY"
```

Returns the account's orders, newest first.

### Get one order

```bash
curl http://127.0.0.1:8000/v1/orders/1 -H "X-API-Key: $API_KEY"
```

Returns `404 Order 1 not found` if the order does not exist or belongs to a
different customer (admins may read any order).

### Cancel an order

```bash
curl -X POST http://127.0.0.1:8000/v1/orders/1/cancel -H "X-API-Key: $API_KEY"
```

- `200` returns the order. Only `pending` orders change: status becomes
  `cancelled` and reserved stock is returned to the product.
- Cancelling an already cancelled order returns `200` with the unchanged order.
- `404` for unknown or foreign orders.

## 5. Admin back office

All admin routes require an admin bearer token. Non-admin callers get
`403 Admin privileges required`.

### Add a product

```bash
curl -X POST http://127.0.0.1:8000/admin/products -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" -d "{\"name\":\"Keyboard\",\"description\":\"Mechanical\",\"price\":49.99,\"stock\":10}"
```

`201` returns `ProductOut`. `price` must be greater than 0, `stock` 0 or more.

### Update a product

`PUT /admin/products/{id}` accepts any of `name`, `description`, `price`,
`stock`; omitted fields stay unchanged.

```bash
curl -X PUT http://127.0.0.1:8000/admin/products/1 -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" -d "{\"price\":44.99,\"stock\":25}"
```

### Discontinue a product

Soft delete: the product is excluded from the catalog and cannot be ordered,
but historical orders keep their reference.

```bash
curl -X DELETE http://127.0.0.1:8000/admin/products/1 -H "Authorization: Bearer $ADMIN_TOKEN"
```

Returns `ProductOut` with `is_discontinued: true`; `404` if unknown.

### Issue or rotate an API key

```bash
curl -X POST http://127.0.0.1:8000/admin/users/2/api-key -H "Authorization: Bearer $ADMIN_TOKEN"
```

Returns `APIKeyOut` once. Calling it again rotates the key and invalidates the
previous one.

### Revoke an API key

```bash
curl -X DELETE http://127.0.0.1:8000/admin/users/2/api-key -H "Authorization: Bearer $ADMIN_TOKEN"
```

Returns `UserOut`; the user can no longer call `/v1/orders`.

### Stats

```bash
curl http://127.0.0.1:8000/admin/stats -H "Authorization: Bearer $ADMIN_TOKEN"
```

### Users and orders

```bash
curl http://127.0.0.1:8000/admin/users -H "Authorization: Bearer $ADMIN_TOKEN"
curl http://127.0.0.1:8000/admin/orders -H "Authorization: Bearer $ADMIN_TOKEN"
```

`/admin/orders` lists orders from both channels (`api` and `password`).

### Deactivate a user

```bash
curl -X DELETE http://127.0.0.1:8000/admin/users/2 -H "Authorization: Bearer $ADMIN_TOKEN"
```

Returns `UserOut` with `is_active: false`. The account can no longer log in
(`403`), its bearer token is rejected (`403`), and its API key stops resolving
(`401`). There is no reactivation endpoint.

## End-to-end walkthrough

```bash
# 1. Log in as the seeded admin
ADMIN_TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login -H "Content-Type: application/json" -d "{\"email\":\"admin@example.com\",\"password\":\"admin-password-123\"}" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 2. Add a product
curl -X POST http://127.0.0.1:8000/admin/products -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" -d "{\"name\":\"Keyboard\",\"description\":\"Mechanical\",\"price\":49.99,\"stock\":10}"

# 3. Register a developer account
curl -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d "{\"email\":\"dev@acme.example\",\"full_name\":\"Dev Acme\",\"password\":\"secret123\"}"

# 4. Issue an API key for that account (assume id 2)
API_KEY=$(curl -s -X POST http://127.0.0.1:8000/admin/users/2/api-key -H "Authorization: Bearer $ADMIN_TOKEN" | python -c "import sys,json;print(json.load(sys.stdin)['api_key'])")

# 5. Browse the catalog (public)
curl "http://127.0.0.1:8000/v1/products?name=key"

# 6. Place an order
curl -X POST http://127.0.0.1:8000/v1/orders -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" -d "{\"items\":[{\"product_id\":1,\"quantity\":2}]}"

# 7. Check order history, cancel the order
curl http://127.0.0.1:8000/v1/orders/me -H "X-API-Key: $API_KEY"
curl -X POST http://127.0.0.1:8000/v1/orders/1/cancel -H "X-API-Key: $API_KEY"

# 8. Check platform stats
curl http://127.0.0.1:8000/admin/stats -H "Authorization: Bearer $ADMIN_TOKEN"
```

## Behaviour notes

- All money values are floats rendered as JSON numbers.
- Stock is reserved at order creation and restored only on cancellation.
- Deleting products is a soft delete; order history remains consistent.
- Tokens and API keys are sample-grade: HMAC-signed token, SHA-256 password
  hash, hashed API key with a clear-text lookup prefix.
- The database schema is created on startup; delete `fastapi_sample.db` to
  reset all data (the admin account is re-seeded on the next start).
