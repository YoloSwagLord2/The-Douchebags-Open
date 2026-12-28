import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.entities import (
    AchievementRule,
    User,
)
from app.schemas.api import (
    AchievementRuleCreate,
    AchievementRuleResponse,
    AchievementRuleUpdate,
)
from app.services.rules import validate_rule_definition
from app.services.scoring import (
    get_round_or_404,
    recompute_achievement_rules,
)

router = APIRouter()


@router.get("/achievement-rules", response_model=list[AchievementRuleResponse])
def list_achievement_rules(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(AchievementRule).order_by(AchievementRule.created_at.desc())).all()


@router.post("/achievement-rules", response_model=AchievementRuleResponse)
def create_achievement_rule(
    payload: AchievementRuleCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    validate_rule_definition(payload.definition)
    if payload.scope_type == "round" and not payload.round_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="round_id is required")
    if payload.scope_type == "tournament" and not payload.tournament_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tournament_id is required")
    rule = AchievementRule(
        name=payload.name,
        scope_type=payload.scope_type,
        tournament_id=payload.tournament_id,
        round_id=payload.round_id,
        title_template=payload.title_template,
        message_template=payload.message_template,
        definition_jsonb=payload.definition,
        icon_preset=payload.icon_preset,
        enabled=payload.enabled,
        created_by_user_id=admin_user.id,
        updated_by_user_id=admin_user.id,
    )
    db.add(rule)
    db.flush()
    tournament_id = rule.tournament_id or get_round_or_404(db, rule.round_id).tournament_id
    recompute_achievement_rules(db, tournament_id=tournament_id, round_id=rule.round_id)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/achievement-rules/{rule_id}", response_model=AchievementRuleResponse)
def update_achievement_rule(
    rule_id: uuid.UUID,
    payload: AchievementRuleUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rule = db.scalar(select(AchievementRule).where(AchievementRule.id == rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement rule not found")
    updates = payload.model_dump(exclude_none=True)
    if "definition" in updates:
        validate_rule_definition(updates["definition"])
        updates["definition_jsonb"] = updates.pop("definition")
    for field, value in updates.items():
        setattr(rule, field, value)
    rule.updated_by_user_id = admin_user.id
    tournament_id = rule.tournament_id or get_round_or_404(db, rule.round_id).tournament_id
    recompute_achievement_rules(db, tournament_id=tournament_id, round_id=rule.round_id)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/achievement-rules/{rule_id}")
def delete_achievement_rule(rule_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    rule = db.scalar(select(AchievementRule).where(AchievementRule.id == rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement rule not found")
    db.delete(rule)
    db.commit()
    return {"status": "ok"}
