from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.logger import write_audit
from app.auth.models import User
from app.auth.security import create_access_token, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.security.permissions import RiskLevel
from app.security.rate_limit import client_key, login_limiter
from app.utils.errors import AuthenticationError, PolicyViolation


router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.get("/setup-status")
def setup_status(db: Annotated[Session, Depends(get_db)]) -> dict[str, bool]:
    return {"setup_required": (db.scalar(select(func.count(User.id))) or 0) == 0}


@router.post("/setup", response_model=TokenResponse)
def setup(credentials: Credentials, request: Request, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    if (db.scalar(select(func.count(User.id))) or 0) > 0:
        raise PolicyViolation("Initial setup has already been completed")
    user = User(
        username=credentials.username,
        password_hash=hash_password(credentials.password),
        is_admin=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    write_audit(
        db,
        action_type="auth.setup",
        summary="Initial administrator account created",
        status="success",
        risk_level=RiskLevel.APPROVAL_REQUIRED,
        user_id=user.id,
        ip_address=client_key(request),
    )
    return TokenResponse(
        access_token=create_access_token(user.id, user.username),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/login", response_model=TokenResponse)
def login(credentials: Credentials, request: Request, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    ip = client_key(request)
    if not login_limiter.check(ip):
        write_audit(
            db,
            action_type="auth.login",
            summary="Login rate limit exceeded",
            status="blocked",
            risk_level=RiskLevel.READ_ONLY,
            ip_address=ip,
        )
        raise AuthenticationError("Too many login attempts; retry later")
    user = db.scalar(select(User).where(User.username == credentials.username))
    if user is None or not verify_password(credentials.password, user.password_hash):
        write_audit(
            db,
            action_type="auth.login",
            summary="Failed login attempt",
            status="failed",
            risk_level=RiskLevel.READ_ONLY,
            ip_address=ip,
            params={"username": credentials.username},
        )
        raise AuthenticationError("Invalid username or password")
    write_audit(
        db,
        action_type="auth.login",
        summary="User logged in",
        status="success",
        risk_level=RiskLevel.READ_ONLY,
        user_id=user.id,
        ip_address=ip,
    )
    return TokenResponse(
        access_token=create_access_token(user.id, user.username),
        expires_in=settings.access_token_expire_minutes * 60,
    )
