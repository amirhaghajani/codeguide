"""User management service."""

from sqlalchemy.orm import Session

from ..models import User
from ..schemas import UserRegister, UserUpdate
from .auth_service import generate_api_key, hash_api_key, hash_password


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

    def issue_api_key(self, user_id: int) -> tuple[User, str]:
        """Provision (or rotate) a developer's API key.

        Returns the user and the plaintext key, which is shown exactly once.
        """
        user = self.get_by_id(user_id)
        plaintext, prefix, key_hash = generate_api_key()
        user.api_key_prefix = prefix
        user.api_key_hash = key_hash
        self.db.commit()
        self.db.refresh(user)
        return user, plaintext

    def revoke_api_key(self, user_id: int) -> User:
        user = self.get_by_id(user_id)
        user.api_key_prefix = None
        user.api_key_hash = None
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_by_api_key(self, key: str) -> User | None:
        """Resolve a plaintext API key to its user, or None if invalid."""
        from .auth_service import parse_api_key

        prefix = parse_api_key(key)
        if prefix is None:
            return None
        user = (
            self.db.query(User)
            .filter(User.api_key_prefix == prefix, User.is_active.is_(True))
            .first()
        )
        if user is None or user.api_key_hash != hash_api_key(key):
            return None
        return user

    def count_all(self) -> int:
        return self.db.query(User).count()
