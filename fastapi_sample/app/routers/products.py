"""Public product catalog routes (versioned developer API).

Read-only browsing is open to everyone; catalog management lives in the
admin router under /admin/products.
"""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import ProductOut
from ..services.product_service import ProductNotFoundError, ProductService

router = APIRouter(prefix="/v1/products", tags=["public-api"])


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
