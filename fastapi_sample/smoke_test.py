"""End-to-end smoke test for the developer-API model.

Flow: admin manages the catalog, a developer account gets an API key, and the
public /v1 API is consumed with X-API-Key like an external integration would.
"""
import os

if os.path.exists("fastapi_sample.db"):
    os.remove("fastapi_sample.db")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

with client:
    assert client.get("/health").json() == {"status": "ok"}

    # public catalog is browsable without credentials
    assert client.get("/v1/products").json() == []

    # admin (seeded) logs in with email/password
    admin_token = client.post(
        "/auth/login", json={"email": "admin@example.com", "password": "admin-password-123"}
    ).json()["access_token"]
    admin_auth = {"Authorization": f"Bearer {admin_token}"}

    # developer account registers interactively, then is issued an API key
    r = client.post(
        "/auth/register",
        json={"email": "dev@acme.example", "full_name": "Acme Developer", "password": "acme-password-123"},
    )
    assert r.status_code == 201, r.text
    dev_user_id = r.json()["id"]

    r = client.post(f"/admin/users/{dev_user_id}/api-key", headers=admin_auth)
    assert r.status_code == 200, r.text
    api_key = r.json()["api_key"]
    assert api_key.startswith("dev_")
    key_auth = {"X-API-Key": api_key}

    # role enforcement
    assert client.get("/v1/orders/me").status_code == 401                      # no key
    assert client.get("/v1/orders/me", headers={"X-API-Key": "dev_bogus_1234"}).status_code == 401
    assert client.post("/admin/products", json={"name": "X", "price": 1}).status_code == 401
    assert client.get("/admin/stats").status_code == 401

    # admin manages the catalog under /admin/products
    p1 = client.post("/admin/products", json={"name": "Keyboard", "description": "Mechanical", "price": 49.99, "stock": 10}, headers=admin_auth).json()
    p2 = client.post("/admin/products", json={"name": "Mouse", "price": 19.99, "stock": 5}, headers=admin_auth).json()
    assert client.put(f"/admin/products/{p2['id']}", json={"price": 24.99}, headers=admin_auth).json()["price"] == 24.99

    # soft delete removes it from the public catalog
    p3 = client.post("/admin/products", json={"name": "Cable", "price": 5.0, "stock": 100}, headers=admin_auth).json()
    assert client.delete(f"/admin/products/{p3['id']}", headers=admin_auth).json()["is_discontinued"] is True
    assert client.get(f"/v1/products/{p3['id']}").status_code == 404
    assert len(client.get("/v1/products").json()) == 2

    # developer places an order through the public API
    r = client.post(
        "/v1/orders",
        json={"items": [{"product_id": p1["id"], "quantity": 2}, {"product_id": p2["id"], "quantity": 1}]},
        headers=key_auth,
    )
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["created_via"] == "api"
    assert abs(order["total"] - (49.99 * 2 + 24.99)) < 0.01

    # history and detail via the API key
    assert client.get("/v1/orders/me", headers=key_auth).json()[0]["id"] == order["id"]
    assert client.get(f"/v1/orders/{order['id']}", headers=key_auth).json()["status"] == "pending"

    # stock enforcement
    assert client.post(
        "/v1/orders", json={"items": [{"product_id": p1["id"], "quantity": 999}]}, headers=key_auth
    ).status_code == 400

    # cancel restores stock
    assert client.post(f"/v1/orders/{order['id']}/cancel", headers=key_auth).json()["status"] == "cancelled"
    assert client.get(f"/v1/products/{p1['id']}").json()["stock"] == 10

    # key rotation invalidates the old key
    new_key = client.post(f"/admin/users/{dev_user_id}/api-key", headers=admin_auth).json()["api_key"]
    assert client.get("/v1/orders/me", headers=key_auth).status_code == 401
    assert client.get("/v1/orders/me", headers={"X-API-Key": new_key}).status_code == 200

    # revocation blocks the developer entirely
    client.delete(f"/admin/users/{dev_user_id}/api-key", headers=admin_auth)
    assert client.get("/v1/orders/me", headers={"X-API-Key": new_key}).status_code == 401

    # admin sees platform-wide state
    stats = client.get("/admin/stats", headers=admin_auth).json()
    assert stats["total_users"] == 2 and stats["total_products"] == 2
    all_orders = client.get("/admin/orders", headers=admin_auth).json()
    assert all_orders[0]["created_via"] == "api"

    # deactivating the user also blocks ordering (even with a fresh key)
    fresh = client.post(f"/admin/users/{dev_user_id}/api-key", headers=admin_auth).json()["api_key"]
    client.delete(f"/admin/users/{dev_user_id}", headers=admin_auth)
    r = client.post(
        "/v1/orders", json={"items": [{"product_id": p1["id"], "quantity": 1}]}, headers={"X-API-Key": fresh}
    )
    assert r.status_code in (401, 403), r.text

print("ALL SMOKE TESTS PASSED")
