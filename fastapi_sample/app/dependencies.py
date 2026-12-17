"""Shared FastAPI dependencies: authentication and role-based authorization."""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .services.auth_service import parse_token
from .services.user_service import UserService

DBSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DBSession,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    """Resolve the bearer token in the Authorization header to a User."""
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    token = authorization[len("Bearer "):]
    try:
        user_id = parse_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))

    user = UserService(db).get_by_id(user_id)
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive")
    return user


def get_api_user(
    db: DBSession,
    x_api_key: Annotated[str | None, Header()] = None,
) -> User:
    """Resolve an X-API-Key header to a developer's User.

    Used by the public /v1 API: external developers authenticate with an
    API key issued by the platform instead of a login token.
    """
    if x_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
        )
    user = UserService(db).get_by_api_key(x_api_key)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return user


def get_current_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require the authenticated user to have admin privileges."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user
