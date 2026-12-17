"""User management service."""

from sqlalchemy.orm import Session

from ..models import User
from ..schemas import UserRegister, UserUpdate
from .auth_service import hash_password


class UserNotFoundError(Exception):
    pass


class EmailAlreadyRegisteredError(Exception):
    pass


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> User:
        user = self.db.get(User, user_id)
        if user is None:
            raise UserNotFoundError(f"User {user_id} not found")
        return user

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email).first()

    def register(self, data: UserRegister) -> User:
        if self.get_by_email(data.email) is not None:
            raise EmailAlreadyRegisteredError(f"{data.email} is already registered")
        user = User(
            email=data.email,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_profile(self, user_id: int, data: UserUpdate) -> User:
        user = self.get_by_id(user_id)
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.password is not None:
            user.hashed_password = hash_password(data.password)
        self.db.commit()
        self.db.refresh(user)
        return user

    def deactivate(self, user_id: int) -> User:
        user = self.get_by_id(user_id)
        user.is_active = False
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_all_users(self) -> list[User]:
        return self.db.query(User).order_by(User.created_at.desc()).all()

    def count_all(self) -> int:
        return self.db.query(User).count()
