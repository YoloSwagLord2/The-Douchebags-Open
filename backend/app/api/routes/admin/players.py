import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.entities import (
    User,
)
from app.models.enums import UserRole
from app.schemas.api import (
    PlayerCreate,
    PlayerResponse,
    PlayerUpdate,
)
from app.services.auth import hash_password
from app.services.media import store_player_photo
from app.utils.serializers import player_response

router = APIRouter()


def ensure_admin_remains(db: Session, user: User, *, role: UserRole, is_active: bool) -> None:
    """Refuse a change that would leave nobody able to open the admin pages."""
    if user.role != UserRole.ADMIN or not user.is_active:
        return
    if role == UserRole.ADMIN and is_active:
        return
    # Lock the admin rows, so two admins cannot remove each other at the same time.
    active_admin_ids = db.scalars(
        select(User.id)
        .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
        .order_by(User.id)
        .with_for_update()
    ).all()
    if not any(admin_id != user.id for admin_id in active_admin_ids):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This is the last active admin. Make someone else admin first.",
        )


@router.get("/players", response_model=list[PlayerResponse])
def list_players(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[PlayerResponse]:
    players = db.scalars(select(User).order_by(User.name.asc())).all()
    return [player_response(player) for player in players]


@router.post("/players", response_model=PlayerResponse)
def create_player(payload: PlayerCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)) -> PlayerResponse:
    existing_email = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")
    existing_username = db.scalar(select(User).where(User.username == payload.username.lower()))
    if existing_username:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    user = User(
        name=payload.name,
        username=payload.username.lower(),
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        hcp=payload.hcp,
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return player_response(user)


@router.patch("/players/{player_id}", response_model=PlayerResponse)
def update_player(
    player_id: uuid.UUID,
    payload: PlayerUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PlayerResponse:
    user = db.scalar(select(User).where(User.id == player_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    changes = payload.model_dump(exclude_none=True)
    ensure_admin_remains(
        db,
        user,
        role=changes.get("role", user.role),
        is_active=changes.get("is_active", user.is_active),
    )
    for field, value in changes.items():
        if field == "email":
            setattr(user, field, value.lower())
        elif field == "password":
            user.password_hash = hash_password(value)
        else:
            setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return player_response(user)


@router.post("/players/{player_id}/photo", response_model=PlayerResponse)
async def upload_player_photo(
    player_id: uuid.UUID,
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PlayerResponse:
    user = db.scalar(select(User).where(User.id == player_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    stored = await store_player_photo(user.id, file)
    user.photo_original_path = stored["original"]
    user.photo_avatar_path = stored["avatar"]
    user.photo_feature_path = stored["feature"]
    db.commit()
    db.refresh(user)
    return player_response(user)


@router.delete("/players/{player_id}/photo", response_model=PlayerResponse)
def delete_player_photo(player_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)) -> PlayerResponse:
    user = db.scalar(select(User).where(User.id == player_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    user.photo_original_path = None
    user.photo_avatar_path = None
    user.photo_feature_path = None
    db.commit()
    db.refresh(user)
    return player_response(user)
