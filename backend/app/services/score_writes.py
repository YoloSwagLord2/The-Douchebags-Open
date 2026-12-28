from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Round, Score, ScoreRevision, Tournament
from app.models.enums import RoundStatus, ScoreChangeSource
from app.schemas.api import ScoreInput


def lock_round_scope(db: Session, round_id: uuid.UUID) -> None:
    """Serialize every write that touches this round's tournament.

    Takes a row lock on the tournament until the transaction ends, so score
    saves, admin overrides and round lock/unlock cannot interleave. Bonus and
    achievement recomputes read tournament-wide state, which is why the lock
    is on the tournament and not on the round. Call this before loading the
    round, so the status that is read afterwards is the committed one.
    """
    tournament_id = select(Round.tournament_id).where(Round.id == round_id).scalar_subquery()
    db.execute(select(Tournament.id).where(Tournament.id == tournament_id).with_for_update())


def ensure_round_open(round_obj: Round) -> None:
    if round_obj.status == RoundStatus.LOCKED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Round is locked")


def apply_score_updates(
    db: Session,
    *,
    round_obj: Round,
    player_id: uuid.UUID,
    scores: list[ScoreInput],
    changed_by_user_id: uuid.UUID,
    change_source: ScoreChangeSource,
) -> list[uuid.UUID]:
    """Upsert scores and write one revision per real change.

    The caller must hold the lock from lock_round_scope. A score that already
    has the submitted value is skipped, so a repeated request (double tap,
    offline retry) does not add revisions or trigger bonuses a second time.
    """
    valid_hole_ids = {hole.id for hole in round_obj.course.holes}
    revision_ids: list[uuid.UUID] = []
    now = datetime.now(timezone.utc)
    for score_input in scores:
        if score_input.hole_id not in valid_hole_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Hole does not belong to this round",
            )
        existing = db.scalar(
            select(Score).where(
                Score.round_id == round_obj.id,
                Score.player_id == player_id,
                Score.hole_id == score_input.hole_id,
            )
        )
        if existing:
            if existing.strokes == score_input.strokes:
                continue
            previous = existing.strokes
            existing.strokes = score_input.strokes
            existing.updated_by_user_id = changed_by_user_id
            score = existing
        else:
            score = Score(
                round_id=round_obj.id,
                player_id=player_id,
                hole_id=score_input.hole_id,
                strokes=score_input.strokes,
                updated_by_user_id=changed_by_user_id,
            )
            db.add(score)
            db.flush()
            previous = None

        revision = ScoreRevision(
            score_id=score.id,
            round_id=round_obj.id,
            player_id=player_id,
            hole_id=score_input.hole_id,
            previous_strokes=previous,
            new_strokes=score_input.strokes,
            change_source=change_source,
            changed_by_user_id=changed_by_user_id,
            created_at=now,
        )
        db.add(revision)
        db.flush()
        revision_ids.append(revision.id)
    return revision_ids
