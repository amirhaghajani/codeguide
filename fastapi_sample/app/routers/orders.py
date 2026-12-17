"""Public order routes (versioned developer API).

External developers authenticate with an X-API-Key header (provisioned by
the platform via the admin router) and act on behalf of their own user.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_api_user
from ..models import User
from ..schemas import OrderCreate, OrderOut
from ..services.order_service import (
    EmptyOrderError,
    InactiveCustomerError,
    OrderService,
    to_order_out,
)
from ..services.product_service import OutOfStockError, ProductNotFoundError

router = APIRouter(prefix="/v1/orders", tags=["public-api"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    data: OrderCreate,
    api_user: Annotated[User, Depends(get_api_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """API key required: place an order on behalf of the key's account."""
    try:
        order = OrderService(db).create_order(api_user.id, data, created_via="api")
    except (ProductNotFoundError, OutOfStockError, EmptyOrderError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except InactiveCustomerError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return to_order_out(order)


@router.get("/me", response_model=list[OrderOut])
def list_my_orders(
    api_user: Annotated[User, Depends(get_api_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[OrderOut]:
    """API key required: list the key account's order history."""
    orders = OrderService(db).list_orders_for_customer(api_user.id)
    return [to_order_out(order) for order in orders]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    api_user: Annotated[User, Depends(get_api_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """API key required: view one of the key account's orders."""
    order = OrderService(db).get_order(order_id)
    if order is None or (order.customer_id != api_user.id and not api_user.is_admin):
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    return to_order_out(order)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: int,
    api_user: Annotated[User, Depends(get_api_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """API key required: cancel one of the key account's pending orders."""
    service = OrderService(db)
    order = service.get_order(order_id)
    if order is None or (order.customer_id != api_user.id and not api_user.is_admin):
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    order = service.cancel_order(order_id)
    return to_order_out(order)
