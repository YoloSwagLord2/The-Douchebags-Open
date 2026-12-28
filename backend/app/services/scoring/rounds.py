"""Loading a round and checking who plays in it."""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    Course,
    Round,
    RoundPlayer,
    Score,
    TournamentPlayer,
    User,
)
from app.schemas.api import (
    RoundMeta,
)


def get_round_or_404(db: Session, round_id: uuid.UUID) -> Round:
    round_obj = db.scalar(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes), joinedload(Round.tournament))
        .where(Round.id == round_id)
    )
    if not round_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Round not found")
    return round_obj


def ensure_player_can_score(db: Session, round_obj: Round, player_id: uuid.UUID) -> None:
    if not _player_ids_for_round(db, round_obj):
        roster_entry = db.scalar(
            select(TournamentPlayer).where(
                TournamentPlayer.tournament_id == round_obj.tournament_id,
                TournamentPlayer.player_id == player_id,
            )
        )
        if not roster_entry:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Player is not in the tournament roster")
        return

    round_roster_entry = db.scalar(
        select(RoundPlayer).where(RoundPlayer.round_id == round_obj.id, RoundPlayer.player_id == player_id)
    )
    if not round_roster_entry:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Player is not in this round roster")


def _player_ids_for_round(db: Session, round_obj: Round) -> list[uuid.UUID]:
    return list(db.scalars(select(RoundPlayer.player_id).where(RoundPlayer.round_id == round_obj.id)).all())


def _players_for_round(db: Session, round_obj: Round) -> list[User]:
    round_player_ids = _player_ids_for_round(db, round_obj)
    if round_player_ids:
        return db.scalars(
            select(User)
            .join(RoundPlayer, RoundPlayer.player_id == User.id)
            .where(RoundPlayer.round_id == round_obj.id)
            .order_by(User.name.asc())
        ).all()
    return db.scalars(
        select(User)
        .join(TournamentPlayer, TournamentPlayer.player_id == User.id)
        .where(TournamentPlayer.tournament_id == round_obj.tournament_id)
        .order_by(User.name.asc())
    ).all()


def _round_roster_maps(db: Session, rounds: list[Round]) -> tuple[dict[uuid.UUID, list[User]], dict[uuid.UUID, set[uuid.UUID]]]:
    players_by_round = {round_obj.id: _players_for_round(db, round_obj) for round_obj in rounds}
    player_ids_by_round = {
        round_id: {player.id for player in players}
        for round_id, players in players_by_round.items()
    }
    return players_by_round, player_ids_by_round


def get_player_scores(db: Session, round_id: uuid.UUID, player_id: uuid.UUID) -> dict[uuid.UUID, int]:
    rows = db.scalars(select(Score).where(Score.round_id == round_id, Score.player_id == player_id)).all()
    return {row.hole_id: row.strokes for row in rows}


def build_round_meta(round_obj: Round) -> RoundMeta:
    return RoundMeta(
        id=round_obj.id,
        tournament_id=round_obj.tournament_id,
        tournament_name=round_obj.tournament.name,
        course_id=round_obj.course_id,
        course_name=round_obj.course.name,
        round_number=round_obj.round_number,
        name=round_obj.name,
        date=round_obj.date,
        status=round_obj.status,
    )
