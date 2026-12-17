"""Administrative routes: catalog management, platform statistics,
developer API key provisioning, and user administration.

These routes are the platform owner's back office and are never part of the
public developer API.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin
from ..models import User
from ..schemas import (
    AdminStats,
    APIKeyOut,
    OrderOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    UserOut,
)
from ..services.admin_service import AdminService
from ..services.order_service import OrderService, to_order_out
from ..services.product_service import ProductNotFoundError, ProductService
from ..services.user_service import UserNotFoundError, UserService

router = APIRouter(prefix="/admin", tags=["admin"])


# --- Catalog management ---

@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(
    data: ProductCreate,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductOut:
    """Admin only: add a product to the catalog."""
    return ProductService(db).create(data)


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    data: ProductUpdate,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductOut:
    """Admin only: update product details, price, or stock."""
    try:
        return ProductService(db).update(product_id, data)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/products/{product_id}", response_model=ProductOut)
def discontinue_product(
    product_id: int,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductOut:
    """Admin only: soft-delete a product from the catalog."""
    try:
        return ProductService(db).discontinue(product_id)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --- Developer API keys ---

@router.post("/users/{user_id}/api-key", response_model=APIKeyOut)
def issue_api_key(
    user_id: int,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> APIKeyOut:
    """Admin only: provision or rotate a developer's API key.

    The plaintext key is returned once and never retrievable again.
    """
    try:
        user, plaintext = UserService(db).issue_api_key(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return APIKeyOut(api_key=plaintext, user_id=user.id, email=user.email)


@router.delete("/users/{user_id}/api-key", response_model=UserOut)
def revoke_api_key(
    user_id: int,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> UserOut:
    """Admin only: revoke a developer's API key."""
    try:
        return UserService(db).revoke_api_key(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --- Statistics and users ---

@router.get("/stats", response_model=AdminStats)
def get_platform_stats(
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminStats:
    """Admin only: platform-wide counts and revenue."""
    return AdminService(db).get_stats()


@router.get("/users", response_model=list[UserOut])
def list_all_users(
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[UserOut]:
    """Admin only: list every registered user."""
    return UserService(db).get_all_users()


@router.get("/orders", response_model=list[OrderOut])
def list_all_orders(
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[OrderOut]:
    """Admin only: every order across the platform (interactive and API)."""
    orders = OrderService(db).list_all_orders()
    return [to_order_out(order) for order in orders]


@router.delete("/users/{user_id}", response_model=UserOut)
def deactivate_user(
    user_id: int,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> UserOut:
    """Admin only: deactivate a user account."""
    try:
        return UserService(db).deactivate(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
