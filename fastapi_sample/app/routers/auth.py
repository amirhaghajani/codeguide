"""Authentication routes: registration and login."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import Token, UserLogin, UserOut, UserRegister
from ..services.auth_service import issue_token, verify_password
from ..services.user_service import EmailAlreadyRegisteredError, UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Annotated[Session, Depends(get_db)]) -> UserOut:
    """Public: create a new customer account."""
    try:
        user = UserService(db).register(data)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return user


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Annotated[Session, Depends(get_db)]) -> Token:
    """Public: exchange email and password for a bearer token."""
    users = UserService(db)
    user = users.get_by_email(data.email)
    if user is None or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive")
    return Token(access_token=issue_token(user.id))
