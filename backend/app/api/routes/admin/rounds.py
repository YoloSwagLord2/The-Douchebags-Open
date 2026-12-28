import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin
from app.api.routes.admin.tournaments import (
    _unique_player_ids,
    _validate_round_player_ids,
)
from app.db.session import get_db
from app.models.entities import (
    BonusAward,
    BonusRule,
    Round,
    RoundPlayer,
    Score,
    TournamentPlayer,
    User,
)
from app.models.enums import (
    BonusAwardTiming,
    RoundStatus,
    ScopeType,
    ScoreChangeSource,
)
from app.schemas.api import (
    RoundCreate,
    RoundResponse,
    RoundUpdate,
    ScorecardResponse,
    ScorecardUpdateRequest,
)
from app.services.score_writes import (
    apply_score_updates,
    ensure_round_open,
    lock_round_scope,
)
from app.services.scoring import (
    award_round_close_bonus_rules,
    build_round_meta,
    compute_round_totals,
    ensure_player_can_score,
    get_active_bonus_points_for_round,
    get_player_scores,
    get_round_or_404,
    recompute_achievement_rules,
    recompute_bonus_rules,
    revoke_round_close_bonus_awards,
)
from app.utils.serializers import bonus_unlock_response, user_summary

router = APIRouter()


@router.get("/rounds", response_model=list[RoundResponse])
def list_rounds(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(Round).options(joinedload(Round.players)).order_by(Round.date.desc(), Round.round_number.desc())).unique().all()


@router.post("/rounds", response_model=RoundResponse)
def create_round(payload: RoundCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    if payload.player_ids is not None and not payload.player_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Choose at least one player for the round",
        )
    data = payload.model_dump(exclude={"player_ids"})
    round_obj = Round(**data)
    db.add(round_obj)
    db.flush()
    player_ids = payload.player_ids
    if player_ids is None:
        player_ids = list(db.scalars(select(TournamentPlayer.player_id).where(TournamentPlayer.tournament_id == payload.tournament_id)).all())
    player_ids = _unique_player_ids(player_ids)
    _validate_round_player_ids(db, payload.tournament_id, player_ids)
    for player_id in player_ids:
        db.add(RoundPlayer(round_id=round_obj.id, player_id=player_id))
    db.commit()
    db.refresh(round_obj)
    return round_obj


@router.patch("/rounds/{round_id}", response_model=RoundResponse)
def update_round(round_id: uuid.UUID, payload: RoundUpdate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    round_obj = db.scalar(select(Round).options(joinedload(Round.players)).where(Round.id == round_id))
    if not round_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Round not found")
    updates = payload.model_dump(exclude_unset=True, exclude={"player_ids"})
    for field, value in updates.items():
        setattr(round_obj, field, value)
    if payload.player_ids is not None:
        if not payload.player_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Choose at least one player for the round",
            )
        player_ids = _unique_player_ids(payload.player_ids)
        removed_player_ids = set(db.scalars(select(RoundPlayer.player_id).where(RoundPlayer.round_id == round_id)).all()) - set(player_ids)
        if removed_player_ids:
            scored_removed_player = db.scalar(
                select(Score.id).where(Score.round_id == round_id, Score.player_id.in_(removed_player_ids)).limit(1)
            )
            if scored_removed_player:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Round has scores for removed players; keep them assigned or create a new round",
                )
        _validate_round_player_ids(db, round_obj.tournament_id, player_ids)
        db.execute(delete(RoundPlayer).where(RoundPlayer.round_id == round_id))
        for player_id in player_ids:
            db.add(RoundPlayer(round_id=round_id, player_id=player_id))
    db.commit()
    db.refresh(round_obj)
    return round_obj


@router.delete("/rounds/{round_id}")
def delete_round(round_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    round_obj = db.scalar(select(Round).where(Round.id == round_id))
    if not round_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Round not found")
    db.delete(round_obj)
    db.commit()
    return {"status": "ok"}


@router.post("/rounds/{round_id}/lock", response_model=RoundResponse)
def lock_round(round_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    lock_round_scope(db, round_id)
    round_obj = db.scalar(select(Round).where(Round.id == round_id))
    if not round_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Round not found")
    round_obj.status = RoundStatus.LOCKED
    round_obj.locked_at = datetime.now(timezone.utc)
    db.flush()
    award_round_close_bonus_rules(db, round_obj)
    db.commit()
    db.refresh(round_obj)
    return round_obj


@router.post("/rounds/{round_id}/unlock", response_model=RoundResponse)
def unlock_round(round_id: uuid.UUID, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    lock_round_scope(db, round_id)
    round_obj = db.scalar(select(Round).where(Round.id == round_id))
    if not round_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Round not found")
    revoke_round_close_bonus_awards(db, round_obj)
    round_obj.status = RoundStatus.OPEN
    round_obj.locked_at = None
    db.commit()
    db.refresh(round_obj)
    return round_obj


@router.get("/rounds/{round_id}/players/{player_id}/scorecard", response_model=ScorecardResponse)
def get_admin_player_scorecard(
    round_id: uuid.UUID,
    player_id: uuid.UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ScorecardResponse:
    round_obj = get_round_or_404(db, round_id)
    player = db.get(User, player_id)
    if not player:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    ensure_player_can_score(db, round_obj, player_id)
    scores_by_hole = get_player_scores(db, round_obj.id, player.id)
    computed = compute_round_totals(round_obj.course, float(player.hcp), scores_by_hole)
    bonus_points = get_active_bonus_points_for_round(
        db,
        player_id=player.id,
        round_id=round_obj.id,
        tournament_id=round_obj.tournament_id,
    )
    computed.totals.bonus_points = bonus_points
    computed.totals.bonus_adjusted_stableford = computed.totals.official_stableford + bonus_points
    active_bonuses = db.scalars(
        select(BonusAward)
        .options(joinedload(BonusAward.bonus_rule))
        .outerjoin(BonusRule, BonusRule.id == BonusAward.bonus_rule_id)
        .where(
            BonusAward.player_id == player.id,
            BonusAward.revoked_at.is_(None),
            (
                (BonusAward.award_timing_snapshot != BonusAwardTiming.ROUND_CLOSE)
                | (BonusAward.round_id == round_obj.id)
            ),
            (
                ((BonusRule.scope_type == ScopeType.ROUND) & (BonusRule.round_id == round_obj.id))
                | ((BonusRule.scope_type == ScopeType.TOURNAMENT) & (BonusRule.tournament_id == round_obj.tournament_id))
                | ((BonusAward.bonus_rule_id.is_(None)) & (BonusAward.round_id == round_obj.id))
            ),
        )
        .order_by(BonusAward.awarded_at.desc())
    ).all()
    return ScorecardResponse(
        round=build_round_meta(round_obj),
        player=user_summary(player),
        holes=computed.holes,
        totals=computed.totals,
        active_bonuses=[bonus_unlock_response(award) for award in active_bonuses],
        newly_unlocked_bonuses=[],
        new_achievements=[],
        new_notifications=[],
    )


@router.put("/rounds/{round_id}/players/{player_id}/scorecard")
def admin_override_scorecard(
    round_id: uuid.UUID,
    player_id: uuid.UUID,
    payload: ScorecardUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    lock_round_scope(db, round_id)
    round_obj = get_round_or_404(db, round_id)
    ensure_player_can_score(db, round_obj, player_id)
    # A locked round is final. Unlock it first to correct a score.
    ensure_round_open(round_obj)
    revision_ids = apply_score_updates(
        db,
        round_obj=round_obj,
        player_id=player_id,
        scores=payload.scores,
        changed_by_user_id=admin_user.id,
        change_source=ScoreChangeSource.ADMIN_OVERRIDE,
    )
    recompute_bonus_rules(db, tournament_id=round_obj.tournament_id, round_id=round_obj.id)
    recompute_achievement_rules(db, tournament_id=round_obj.tournament_id, round_id=round_obj.id)
    db.commit()
    return {"status": "ok", "revisions": [str(item) for item in revision_ids]}
