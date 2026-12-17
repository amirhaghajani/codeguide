"""End-to-end smoke test: register, login, admin CRUD, ordering, permissions."""
import os
os.remove("fastapi_sample.db") if os.path.exists("fastapi_sample.db") else None

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

with client:
    # health
    assert client.get("/health").json() == {"status": "ok"}

    # public product listing is empty
    assert client.get("/products").json() == []

    # register + login
    r = client.post("/auth/register", json={"email": "jane@example.com", "full_name": "Jane Doe", "password": "jane-password-123"})
    assert r.status_code == 201, r.text
    jane_token = client.post("/auth/login", json={"email": "jane@example.com", "password": "jane-password-123"}).json()["access_token"]
    jane_auth = {"Authorization": f"Bearer {jane_token}"}

    # admin login (seeded)
    admin_token = client.post("/auth/login", json={"email": "admin@example.com", "password": "admin-password-123"}).json()["access_token"]
    admin_auth = {"Authorization": f"Bearer {admin_token}"}

    # role enforcement
    assert client.post("/products", json={"name": "X", "price": 1}, headers=jane_auth).status_code == 403
    assert client.get("/admin/stats").status_code == 401

    # admin creates products
    p1 = client.post("/products", json={"name": "Keyboard", "description": "Mechanical", "price": 49.99, "stock": 10}, headers=admin_auth).json()
    p2 = client.post("/products", json={"name": "Mouse", "price": 19.99, "stock": 5}, headers=admin_auth).json()

    # admin updates
    assert client.put(f"/products/{p2['id']}", json={"price": 24.99}, headers=admin_auth).json()["price"] == 24.99

    # soft delete removes product from the public catalog
    p3 = client.post("/products", json={"name": "Cable", "price": 5.0, "stock": 100}, headers=admin_auth).json()
    assert client.delete(f"/products/{p3['id']}", headers=admin_auth).json()["is_discontinued"] is True
    assert client.get(f"/products/{p3['id']}").status_code == 404
    assert len(client.get("/products").json()) == 2

    # ordering
    r = client.post("/orders", json={"items": [{"product_id": p1["id"], "quantity": 2}, {"product_id": p2["id"], "quantity": 1}]}, headers=jane_auth)
    assert r.status_code == 201, r.text
    order = r.json()
    assert abs(order["total"] - (49.99 * 2 + 24.99)) < 0.01
    assert client.get("/orders/me", headers=jane_auth).json()[0]["id"] == order["id"]
    assert client.get("/orders", headers=jane_auth).status_code in (405, 404)

    # stock enforced
    assert client.post("/orders", json={"items": [{"product_id": p1["id"], "quantity": 999}]}, headers=jane_auth).status_code == 400

    # cancel restores stock
    cancelled = client.post(f"/orders/{order['id']}/cancel", headers=jane_auth).json()
    assert cancelled["status"] == "cancelled"
    assert client.get(f"/products/{p1['id']}").json()["stock"] == 10

    # profile update
    assert client.put("/users/me", json={"full_name": "Jane Smith"}, headers=jane_auth).json()["full_name"] == "Jane Smith"

    # admin stats + user admin
    stats = client.get("/admin/stats", headers=admin_auth).json()
    assert stats["total_users"] == 2 and stats["total_products"] == 2
    assert client.get("/admin/users", headers=admin_auth).json()[0]["email"] == "jane@example.com"
    assert client.delete("/admin/users/2", headers=admin_auth).json()["is_active"] is False

    # inactive user cannot order
    assert client.post("/orders", json={"items": [{"product_id": p1["id"], "quantity": 1}]}, headers=jane_auth).status_code == 403

print("ALL SMOKE TESTS PASSED")
