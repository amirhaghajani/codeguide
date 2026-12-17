"""Admin service: platform-wide statistics and user administration."""

from sqlalchemy.orm import Session

from ..schemas import AdminStats
from .order_service import OrderService
from .product_service import ProductService
from .user_service import UserService


class AdminService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserService(db)
        self.products = ProductService(db)
        self.orders = OrderService(db)

    def get_stats(self) -> AdminStats:
        return AdminStats(
            total_users=self.users.count_all(),
            total_products=self.products.count_all(),
            total_orders=self.orders.count_all(),
            revenue=self.orders.total_revenue(),
        )
