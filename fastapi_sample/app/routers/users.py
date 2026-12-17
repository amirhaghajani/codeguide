"""User profile routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import User
from ..schemas import UserOut, UserUpdate
from ..services.user_service import UserNotFoundError, UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: Annotated[User, Depends(get_current_user)]) -> UserOut:
    """Authenticated: return the profile of the calling user."""
    return current_user


@router.put("/me", response_model=UserOut)
def update_current_user(
    data: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserOut:
    """Authenticated: update the calling user's name and/or password."""
    return UserService(db).update_profile(current_user.id, data)


@router.get("/{user_id}", response_model=UserOut)
def read_user(
    user_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserOut:
    """Authenticated: view another user's public profile."""
    try:
        return UserService(db).get_by_id(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
