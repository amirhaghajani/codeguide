"""Product catalog service: CRUD and stock operations."""

from sqlalchemy.orm import Session

from ..models import Product
from ..schemas import ProductCreate, ProductUpdate


class ProductNotFoundError(Exception):
    pass


class OutOfStockError(Exception):
    pass


class ProductService:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, product_id: int) -> Product:
        product = self.db.get(Product, product_id)
        if product is None or product.is_discontinued:
            raise ProductNotFoundError(f"Product {product_id} not found")
        return product

    def list_products(self, name: str | None = None) -> list[Product]:
        query = self.db.query(Product).filter(Product.is_discontinued.is_(False))
        if name is not None:
            query = query.filter(Product.name.ilike(f"%{name}%"))
        return query.order_by(Product.name).all()

    def create(self, data: ProductCreate) -> Product:
        product = Product(**data.model_dump())
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def update(self, product_id: int, data: ProductUpdate) -> Product:
        product = self.get_by_id(product_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(product, field, value)
        self.db.commit()
        self.db.refresh(product)
        return product

    def discontinue(self, product_id: int) -> Product:
        """Soft-delete: mark the product as discontinued instead of removing it."""
        product = self.get_by_id(product_id)
        product.is_discontinued = True
        self.db.commit()
        self.db.refresh(product)
        return product

    def reserve_stock(self, product_id: int, quantity: int) -> float:
        """Validate stock and deduct it. Returns the unit price charged.

        Used by OrderService so order creation and stock management stay
        consistent within a single service boundary.
        """
        product = self.get_by_id(product_id)
        if product.stock < quantity:
            raise OutOfStockError(
                f"Product {product_id} has only {product.stock} in stock"
            )
        product.stock -= quantity
        self.db.flush()
        return product.price

    def count_all(self) -> int:
        return self.db.query(Product).filter(Product.is_discontinued.is_(False)).count()
