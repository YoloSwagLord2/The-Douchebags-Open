import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.entities import (
    Notification,
    NotificationRecipient,
    RoundPlayer,
    TournamentPlayer,
    User,
)
from app.models.enums import (
    NotificationSourceType,
    NotificationType,
)
from app.schemas.api import (
    InboxClearRequest,
    NotificationCreate,
    NotificationResponse,
)
from app.services.notifications import create_notification
from app.services.scoring import (
    get_round_or_404,
)
from app.utils.serializers import notification_response

router = APIRouter()


@router.get("/notifications", response_model=list[NotificationResponse])
def admin_notifications(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    notifications = db.scalars(
        select(Notification).options(joinedload(Notification.recipients)).order_by(Notification.created_at.desc())
    ).all()
    responses = []
    for notification in notifications:
        recipient = notification.recipients[0] if notification.recipients else None
        if recipient:
            responses.append(notification_response(notification, recipient))
    return responses


@router.post("/notifications")
def create_admin_notification(
    payload: NotificationCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.target_type == "individual":
        if not payload.user_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required")
        recipient_ids = [payload.user_id]
    elif payload.target_type == "round_roster":
        if not payload.round_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="round_id is required")
        round_obj = get_round_or_404(db, payload.round_id)
        recipient_ids = db.scalars(select(RoundPlayer.player_id).where(RoundPlayer.round_id == round_obj.id)).all()
        if not recipient_ids:
            recipient_ids = db.scalars(
                select(TournamentPlayer.player_id).where(TournamentPlayer.tournament_id == round_obj.tournament_id)
            ).all()
    elif payload.target_type == "tournament_roster":
        if not payload.tournament_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tournament_id is required")
        recipient_ids = db.scalars(
            select(TournamentPlayer.player_id).where(TournamentPlayer.tournament_id == payload.tournament_id)
        ).all()
    else:
        recipient_ids = db.scalars(select(User.id).where(User.is_active.is_(True))).all()

    notification = create_notification(
        db,
        title=payload.title,
        body=payload.body,
        recipients=recipient_ids,
        notification_type=NotificationType.ADMIN_MESSAGE,
        source_type=NotificationSourceType.ADMIN_MESSAGE,
        source_id=None,
        priority=payload.priority,
        created_by_user_id=admin_user.id,
    )
    db.commit()
    return {"status": "ok", "notification_id": str(notification.id)}


@router.post("/notifications/clear-inbox")
def clear_notification_inbox(
    payload: InboxClearRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.target_type == "individual":
        user = db.scalar(select(User).where(User.id == payload.user_id))
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
        statement = delete(NotificationRecipient).where(NotificationRecipient.user_id == payload.user_id)
    else:
        statement = delete(NotificationRecipient)
    result = db.execute(statement)
    db.commit()
    return {"status": "ok", "cleared_messages": result.rowcount or 0}


@router.delete("/notifications/{notification_id}")
def delete_admin_notification(notification_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    notification = db.scalar(select(Notification).where(Notification.id == notification_id))
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    db.delete(notification)
    db.commit()
    return {"status": "ok"}
