from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import (
    AppSetting,
    User,
)
from app.schemas.api import (
    AppearanceResponse,
)
from app.services.appearance import BACKGROUND_SLOT_KEYS, get_appearance, upsert_setting
from app.services.media import store_ui_background

router = APIRouter()


@router.get("/appearance", response_model=AppearanceResponse)
def appearance(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> AppearanceResponse:
    return get_appearance(db)


@router.post("/appearance/backgrounds/{slot}", response_model=AppearanceResponse)
async def upload_appearance_background(
    slot: str,
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AppearanceResponse:
    key = BACKGROUND_SLOT_KEYS.get(slot)
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Background slot not found")
    upsert_setting(db, key, await store_ui_background(slot, file))
    db.commit()
    return get_appearance(db)


@router.delete("/appearance/backgrounds/{slot}", response_model=AppearanceResponse)
def delete_appearance_background(
    slot: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AppearanceResponse:
    key = BACKGROUND_SLOT_KEYS.get(slot)
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Background slot not found")
    setting = db.get(AppSetting, key)
    if setting:
        media_path = get_settings().media_root / setting.value
        if media_path.exists():
            try:
                media_path.unlink()
            except OSError:
                pass
        db.delete(setting)
        db.commit()
    return get_appearance(db)
