"""Administrative routes: platform statistics and user administration."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin
from ..models import User
from ..schemas import AdminStats, UserOut
from ..services.admin_service import AdminService
from ..services.user_service import UserNotFoundError, UserService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStats)
def get_platform_stats(
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminStats:
    """Admin only: platform-wide counts and revenue."""
    return AdminService(db).get_stats()


@router.get("/users", response_model=list[UserOut])
def list_all_users(
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[UserOut]:
    """Admin only: list every registered user."""
    return UserService(db).get_all_users()


@router.delete("/users/{user_id}", response_model=UserOut)
def deactivate_user(
    user_id: int,
    admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> UserOut:
    """Admin only: deactivate a user account."""
    try:
        return UserService(db).deactivate(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
