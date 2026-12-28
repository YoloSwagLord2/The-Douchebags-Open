from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import User
from app.schemas.api import AuthLoginRequest, AuthResponse, UserSummary
from app.services.auth import create_access_token, verify_password
from app.services.rate_limit import FailureLimiter

router = APIRouter(prefix="/auth", tags=["auth"])

settings = get_settings()
login_limiter = FailureLimiter(settings.login_max_failures, settings.login_failure_window_seconds)


def _user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        hcp=float(user.hcp),
        may_edit_pins=user.may_edit_pins,
        photo_avatar_url=f"/media/{user.photo_avatar_path}" if user.photo_avatar_path else None,
        photo_feature_url=f"/media/{user.photo_feature_path}" if user.photo_feature_path else None,
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: AuthLoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    username = payload.username.lower()
    client_host = request.client.host if request.client else "unknown"
    limiter_key = f"{client_host}|{username}"
    retry_after = login_limiter.retry_after(limiter_key)
    if retry_after:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Try again in a few minutes.",
            headers={"Retry-After": str(retry_after)},
        )
    user = db.scalar(select(User).where(User.username == username))
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        login_limiter.record_failure(limiter_key)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    login_limiter.reset(limiter_key)
    return AuthResponse(access_token=create_access_token(str(user.id)), user=_user_summary(user))


@router.get("/me", response_model=UserSummary)
def me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return _user_summary(current_user)

