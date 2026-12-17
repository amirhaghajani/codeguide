"""Order routes: placing orders and viewing order history."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Order, User
from ..schemas import OrderCreate, OrderItemOut, OrderOut
from ..services.order_service import (
    EmptyOrderError,
    InactiveCustomerError,
    OrderService,
)
from ..services.product_service import OutOfStockError, ProductNotFoundError

router = APIRouter(prefix="/orders", tags=["orders"])


def _to_order_out(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        customer_id=order.customer_id,
        status=order.status,
        total=order.total,
        created_at=order.created_at,
        items=[
            OrderItemOut(
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                unit_price=item.unit_price,
            )
            for item in order.items
        ],
    )


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    data: OrderCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """Authenticated: place an order for one or more products."""
    try:
        order = OrderService(db).create_order(current_user.id, data)
    except (ProductNotFoundError, OutOfStockError, EmptyOrderError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except InactiveCustomerError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return _to_order_out(order)


@router.get("/me", response_model=list[OrderOut])
def list_my_orders(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[OrderOut]:
    """Authenticated: list the calling user's order history."""
    orders = OrderService(db).list_orders_for_customer(current_user.id)
    return [_to_order_out(order) for order in orders]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """Authenticated: view one of the calling user's orders."""
    order = OrderService(db).get_order(order_id)
    if order is None or (order.customer_id != current_user.id and not current_user.is_admin):
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    return _to_order_out(order)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderOut:
    """Authenticated: cancel one of the calling user's pending orders."""
    service = OrderService(db)
    order = service.get_order(order_id)
    if order is None or (order.customer_id != current_user.id and not current_user.is_admin):
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    order = service.cancel_order(order_id)
    return _to_order_out(order)
