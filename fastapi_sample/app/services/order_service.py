"""Order service.

Depends on ProductService (validates products, checks stock, and provides
unit prices used to calculate the order total) and UserService (looks up
customers and verifies they are active).
"""

from sqlalchemy.orm import Session

from ..models import Order, OrderItem, User
from ..schemas import OrderCreate, OrderItemOut, OrderOut
from .product_service import ProductService
from .user_service import UserService


def to_order_out(order: Order) -> OrderOut:
    """Map an Order ORM object to its API response schema."""
    return OrderOut(
        id=order.id,
        customer_id=order.customer_id,
        status=order.status,
        created_via=order.created_via,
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


class InactiveCustomerError(Exception):
    pass


class EmptyOrderError(Exception):
    pass


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.products = ProductService(db)
        self.users = UserService(db)

    def create_order(
        self, customer_id: int, data: OrderCreate, created_via: str = "password"
    ) -> Order:
        """Create an order, reserving stock and computing the total.

        `created_via` records whether the order came from an interactive
        login ("password") or a developer API key ("api").
        """
        customer = self.users.get_by_id(customer_id)
        if not customer.is_active:
            raise InactiveCustomerError(f"User {customer_id} is inactive")

        order = Order(
            customer_id=customer_id,
            status="pending",
            created_via=created_via,
            total=0.0,
        )
        self.db.add(order)
        self.db.flush()

        total = 0.0
        for item in data.items:
            # ProductService validates the product exists, enforces stock,
            # deducts it, and tells us which unit price to charge.
            unit_price = self.products.reserve_stock(item.product_id, item.quantity)
            order_item = OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=unit_price,
            )
            self.db.add(order_item)
            order.items.append(order_item)
            total += unit_price * item.quantity

        if total <= 0:
            self.db.rollback()
            raise EmptyOrderError("Order total must be positive")

        order.total = total
        self.db.commit()
        self.db.refresh(order)
        return order

    def get_order(self, order_id: int) -> Order | None:
        return self.db.get(Order, order_id)

    def list_orders_for_customer(self, customer_id: int) -> list[Order]:
        return (
            self.db.query(Order)
            .filter(Order.customer_id == customer_id)
            .order_by(Order.created_at.desc())
            .all()
        )

    def list_all_orders(self) -> list[Order]:
        return self.db.query(Order).order_by(Order.created_at.desc()).all()

    def cancel_order(self, order_id: int) -> Order | None:
        """Cancel a pending order and return the reserved stock."""
        order = self.get_order(order_id)
        if order is None or order.status != "pending":
            return order
        from ..models import Product
        for item in order.items:
            product = self.db.get(Product, item.product_id)
            if product is not None:
                product.stock += item.quantity
        order.status = "cancelled"
        self.db.commit()
        self.db.refresh(order)
        return order

    def total_revenue(self) -> float:
        """Sum of totals of all non-cancelled orders (used by admin stats)."""
        orders = self.db.query(Order).filter(Order.status != "cancelled").all()
        return sum(order.total for order in orders)

    def count_all(self) -> int:
        return self.db.query(Order).count()
