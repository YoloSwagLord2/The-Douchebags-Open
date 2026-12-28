import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.entities import (
    BonusAward,
    BonusRule,
    User,
)
from app.models.enums import (
    BonusAnimationPreset,
    BonusAwardTiming,
    NotificationSourceType,
    NotificationType,
    ScopeType,
)
from app.schemas.api import (
    BonusAwardResponse,
    BonusRuleCreate,
    BonusRuleOverviewResponse,
    BonusRuleResponse,
    BonusRuleUpdate,
    ManualBonusAwardCreate,
)
from app.services.notifications import create_notification
from app.services.rules import validate_rule_definition
from app.services.scoring import (
    ensure_player_can_score,
    get_round_or_404,
)
from app.utils.serializers import bonus_award_response

router = APIRouter()


@router.get("/bonus-rules", response_model=list[BonusRuleOverviewResponse])
def list_bonus_rules(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    rules = db.scalars(select(BonusRule).order_by(BonusRule.created_at.desc())).all()
    if not rules:
        return []

    rule_ids = [rule.id for rule in rules]
    active_awards = db.scalars(
        select(BonusAward)
        .where(BonusAward.bonus_rule_id.in_(rule_ids), BonusAward.revoked_at.is_(None))
        .order_by(BonusAward.awarded_at.desc())
    ).all()
    player_ids = {award.player_id for award in active_awards}
    players_by_id = {
        player.id: player
        for player in db.scalars(select(User).where(User.id.in_(player_ids))).all()
    } if player_ids else {}

    awards_by_rule: dict[uuid.UUID, list[BonusAward]] = {rule.id: [] for rule in rules}
    for award in active_awards:
        awards_by_rule.setdefault(award.bonus_rule_id, []).append(award)

    response = []
    for rule in rules:
        awards = awards_by_rule.get(rule.id, [])
        response.append(
            {
                "id": rule.id,
                "name": rule.name,
                "scope_type": rule.scope_type,
                "tournament_id": rule.tournament_id,
                "round_id": rule.round_id,
                "points": rule.points,
                "winner_message": rule.winner_message,
                "definition_jsonb": rule.definition_jsonb,
                "animation_preset": rule.animation_preset,
                "animation_lottie_url": rule.animation_lottie_url,
                "award_timing": rule.award_timing,
                "repeat_limit": rule.repeat_limit,
                "winner_selection": rule.winner_selection,
                "winner_selection_count": rule.winner_selection_count,
                "enabled": rule.enabled,
                "active_awards_count": len(awards),
                "latest_awarded_at": awards[0].awarded_at if awards else None,
                "active_awards": [
                    {
                        "id": award.id,
                        "player_id": award.player_id,
                        "player_name": players_by_id[award.player_id].name if award.player_id in players_by_id else "Unknown player",
                        "points_snapshot": award.points_snapshot,
                        "awarded_at": award.awarded_at,
                        "message_snapshot": award.message_snapshot,
                    }
                    for award in awards[:5]
                ],
            }
        )
    return response


@router.post("/bonus-rules", response_model=BonusRuleResponse)
def create_bonus_rule(payload: BonusRuleCreate, admin_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    validate_rule_definition(payload.definition)
    if payload.scope_type == "round" and not payload.round_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="round_id is required")
    if payload.scope_type == "tournament" and not payload.tournament_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tournament_id is required")
    rule = BonusRule(
        name=payload.name,
        scope_type=payload.scope_type,
        tournament_id=payload.tournament_id,
        round_id=payload.round_id,
        points=payload.points,
        winner_message=payload.winner_message,
        definition_jsonb=payload.definition,
        animation_preset=payload.animation_preset,
        animation_lottie_url=payload.animation_lottie_url,
        award_timing=payload.award_timing,
        repeat_limit=payload.repeat_limit,
        winner_selection=payload.winner_selection,
        winner_selection_count=payload.winner_selection_count,
        enabled=payload.enabled,
        created_by_user_id=admin_user.id,
        updated_by_user_id=admin_user.id,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/bonus-rules/{rule_id}", response_model=BonusRuleResponse)
def update_bonus_rule(
    rule_id: uuid.UUID,
    payload: BonusRuleUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rule = db.scalar(select(BonusRule).where(BonusRule.id == rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bonus rule not found")
    previous_tournament_id = rule.tournament_id
    previous_round_id = rule.round_id
    updates = payload.model_dump(exclude_unset=True)
    if "definition" in updates:
        validate_rule_definition(updates["definition"])
        updates["definition_jsonb"] = updates.pop("definition")
    for field, value in updates.items():
        setattr(rule, field, value)
    if rule.scope_type == ScopeType.ROUND:
        rule.tournament_id = None
        if not rule.round_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="round_id is required")
    if rule.scope_type == ScopeType.TOURNAMENT:
        rule.round_id = None
        if not rule.tournament_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tournament_id is required")
    rule.updated_by_user_id = admin_user.id
    if updates:
        now = datetime.now(timezone.utc)
        awards = db.scalars(
            select(BonusAward).where(BonusAward.bonus_rule_id == rule.id, BonusAward.revoked_at.is_(None))
        ).all()
        for award in awards:
            award.revoked_at = now
            award.revoked_reason = (
                "Rule scope changed"
                if previous_tournament_id != rule.tournament_id or previous_round_id != rule.round_id
                else "Rule changed"
            )
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/bonus-rules/{rule_id}")
def delete_bonus_rule(rule_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.scalar(select(BonusRule).where(BonusRule.id == rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bonus rule not found")
    db.delete(rule)
    db.commit()
    return {"status": "ok"}


@router.post("/bonus-rules/{rule_id}/reset-awards")
def reset_bonus_rule_awards(rule_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.scalar(select(BonusRule).where(BonusRule.id == rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bonus rule not found")
    now = datetime.now(timezone.utc)
    awards = db.scalars(
        select(BonusAward).where(BonusAward.bonus_rule_id == rule_id, BonusAward.revoked_at.is_(None))
    ).all()
    for award in awards:
        award.revoked_at = now
        award.revoked_reason = "Admin reset"
    rule.reset_cycle = (rule.reset_cycle or 1) + 1
    db.commit()
    return {"status": "ok", "reset_awards": len(awards), "reset_cycle": rule.reset_cycle}


@router.post("/bonus-awards/manual", response_model=BonusAwardResponse)
def create_manual_bonus_award(
    payload: ManualBonusAwardCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    round_obj = get_round_or_404(db, payload.round_id)
    player = db.get(User, payload.player_id)
    if not player:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    ensure_player_can_score(db, round_obj, player.id)
    now = datetime.now(timezone.utc)
    award_id = uuid.uuid4()
    award = BonusAward(
        id=award_id,
        bonus_rule_id=None,
        player_id=player.id,
        round_id=round_obj.id,
        tournament_id=round_obj.tournament_id,
        trigger_score_revision_id=None,
        occurrence_key=f"manual:{award_id}",
        logical_key=f"manual:{award_id}",
        reset_cycle=1,
        award_timing_snapshot=BonusAwardTiming.LIVE,
        points_snapshot=payload.points,
        manual_title=payload.title,
        message_snapshot=payload.message,
        animation_preset_snapshot=BonusAnimationPreset.CONFETTI,
        animation_lottie_url_snapshot=None,
        awarded_at=now,
    )
    db.add(award)
    db.flush()
    create_notification(
        db,
        title=payload.title,
        body=payload.message,
        recipients=[player.id],
        notification_type=NotificationType.BONUS,
        source_type=NotificationSourceType.BONUS_AWARD,
        source_id=award.id,
        created_by_user_id=admin_user.id,
    )
    db.commit()
    db.refresh(award)
    return bonus_award_response(award)
