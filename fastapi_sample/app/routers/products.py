"""Product catalog routes: public browsing, admin-managed CRUD."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin
from ..models import User
from ..schemas import ProductCreate, ProductOut, ProductUpdate
from ..services.product_service import ProductNotFoundError, ProductService

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductOut])
def list_products(
    db: Annotated[Session, Depends(get_db)],
    name: Optional[str] = None,
) -> list[ProductOut]:
    """Public: list active products, optionally filtered by name."""
    return ProductService(db).list_products(name=name)


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> ProductOut:
    """Public: view a single product."""
    try:
        return ProductService(db).get_by_id(product_id)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> ProductOut:
    """Admin only: add a product to the catalog."""
    return ProductService(db).create(data)


@router.put("/{product_id}", response_model=ProductOut)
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


@router.delete("/{product_id}", response_model=ProductOut)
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
