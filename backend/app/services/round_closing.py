from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Round, Score
from app.models.enums import RoundStatus
from app.services.scoring import award_round_close_bonus_rules
from app.services.scoring.rounds import _players_for_round


def close_round(db: Session, round_obj: Round) -> None:
    """Lock a round and grant its round-close bonuses. The caller holds the tournament lock and commits."""
    round_obj.status = RoundStatus.LOCKED
    round_obj.locked_at = datetime.now(timezone.utc)
    db.flush()
    award_round_close_bonus_rules(db, round_obj)


def missing_scores(db: Session, round_obj: Round) -> list[str]:
    """Players without a score on every hole, as 'Ties (Dag 1: 7/9)'."""
    hole_count = len(round_obj.course.holes)
    scored: dict[uuid.UUID, int] = dict(
        db.execute(
            select(Score.player_id, func.count(Score.id)).where(Score.round_id == round_obj.id).group_by(Score.player_id)
        ).tuples().all()
    )
    round_name = (round_obj.name or "").strip() or f"Round {round_obj.round_number}"
    return [
        f"{player.name} ({round_name}: {scored.get(player.id, 0)}/{hole_count})"
        for player in _players_for_round(db, round_obj)
        if scored.get(player.id, 0) < hole_count
    ]
