"""Application entry point: creates tables, registers routers, seeds an admin."""

from fastapi import FastAPI

from .database import Base, SessionLocal, engine
from .routers import admin, auth, orders, products, users
from .services.auth_service import hash_password

app = FastAPI(title="fastapi_sample", version="1.0.0")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(admin.router)


@app.on_event("startup")
def on_startup() -> None:
    """Create tables and seed a default admin account for first-run convenience."""
    Base.metadata.create_all(bind=engine)
    from .models import User

    db = SessionLocal()
    try:
        exists = db.query(User).filter(User.is_admin.is_(True)).first()
        if exists is None:
            db.add(
                User(
                    email="admin@example.com",
                    full_name="Site Admin",
                    hashed_password=hash_password("admin-password-123"),
                    is_admin=True,
                )
            )
            db.commit()
    finally:
        db.close()


@app.get("/health", tags=["health"])
def health_check() -> dict:
    """Public: simple liveness probe."""
    return {"status": "ok"}
