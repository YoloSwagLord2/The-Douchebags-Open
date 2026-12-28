import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.entities import (
    Round,
    RoundPlayer,
    Score,
    Tournament,
    TournamentPlayer,
    User,
)
from app.models.enums import RoundStatus
from app.schemas.api import (
    TournamentCloseResponse,
    TournamentCreate,
    TournamentResponse,
    TournamentRosterUpdate,
    TournamentUpdate,
)
from app.services.round_closing import close_round, missing_scores

router = APIRouter()


@router.get("/tournaments", response_model=list[TournamentResponse])
def list_tournaments(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(Tournament).options(joinedload(Tournament.players)).order_by(Tournament.date.desc())).unique().all()


@router.post("/tournaments", response_model=TournamentResponse)
def create_tournament(payload: TournamentCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    tournament = Tournament(**payload.model_dump())
    db.add(tournament)
    db.commit()
    db.refresh(tournament)
    return tournament


@router.patch("/tournaments/{tournament_id}", response_model=TournamentResponse)
def update_tournament(
    tournament_id: uuid.UUID,
    payload: TournamentUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id))
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(tournament, field, value)
    db.commit()
    db.refresh(tournament)
    return tournament


@router.delete("/tournaments/{tournament_id}")
def delete_tournament(
    tournament_id: uuid.UUID,
    force: bool = False,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id).with_for_update())
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    score_count = db.scalar(
        select(func.count(Score.id)).join(Round, Round.id == Score.round_id).where(Round.tournament_id == tournament_id)
    )
    if score_count and not force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Tournament has {score_count} recorded scores",
        )
    db.delete(tournament)
    db.commit()
    return {"status": "ok"}


@router.post("/tournaments/{tournament_id}/close", response_model=TournamentCloseResponse)
def close_tournament(
    tournament_id: uuid.UUID,
    force: bool = False,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TournamentCloseResponse:
    """Lock every open round. A tournament is closed when all its rounds are locked."""
    # The same row lock as score saves use, so no score can slip in halfway.
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id).with_for_update())
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    rounds = db.scalars(
        select(Round).where(Round.tournament_id == tournament_id).order_by(Round.round_number.asc())
    ).all()
    if not rounds:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Tournament has no rounds to close")
    open_rounds = [round_obj for round_obj in rounds if round_obj.status != RoundStatus.LOCKED]
    if not force:
        missing = [item for round_obj in open_rounds for item in missing_scores(db, round_obj)]
        if missing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=", ".join(missing))
    # In round order: a later round's bonus can depend on an earlier round.
    for round_obj in open_rounds:
        close_round(db, round_obj)
    db.commit()
    return TournamentCloseResponse(locked_rounds=len(open_rounds))


@router.put("/tournaments/{tournament_id}/players")
def update_roster(
    tournament_id: uuid.UUID,
    payload: TournamentRosterUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id))
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    existing_player_ids = set(
        db.scalars(select(TournamentPlayer.player_id).where(TournamentPlayer.tournament_id == tournament_id)).all()
    )
    next_player_ids = set(_unique_player_ids(payload.player_ids))
    removed_player_ids = existing_player_ids - next_player_ids
    if removed_player_ids:
        scored_removed_player = db.scalar(
            select(Score.id)
            .join(Round, Round.id == Score.round_id)
            .where(Round.tournament_id == tournament_id, Score.player_id.in_(removed_player_ids))
            .limit(1)
        )
        if scored_removed_player:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Tournament roster has scores for removed players; keep them assigned to preserve score history",
            )
    added_player_ids = next_player_ids - existing_player_ids
    db.execute(delete(TournamentPlayer).where(TournamentPlayer.tournament_id == tournament_id))
    for player_id in next_player_ids:
        player_obj = db.get(User, player_id)
        db.add(TournamentPlayer(tournament_id=tournament_id, player_id=player_id, hcp=float(player_obj.hcp) if player_obj else None))
    round_ids = db.scalars(select(Round.id).where(Round.tournament_id == tournament_id)).all()
    if removed_player_ids and round_ids:
        db.execute(
            delete(RoundPlayer).where(
                RoundPlayer.round_id.in_(round_ids),
                RoundPlayer.player_id.in_(removed_player_ids),
            )
        )
    if added_player_ids and round_ids:
        existing_round_players = set(
            db.scalars(
                select(RoundPlayer.player_id).where(
                    RoundPlayer.round_id.in_(round_ids),
                    RoundPlayer.player_id.in_(added_player_ids),
                )
            ).all()
        )
        for round_id in round_ids:
            for player_id in added_player_ids:
                if player_id not in existing_round_players:
                    db.add(RoundPlayer(round_id=round_id, player_id=player_id))
    db.commit()
    return {"status": "ok"}


def _validate_round_player_ids(db: Session, tournament_id: uuid.UUID, player_ids: list[uuid.UUID]) -> None:
    if not player_ids:
        return
    tournament_player_ids = set(
        db.scalars(select(TournamentPlayer.player_id).where(TournamentPlayer.tournament_id == tournament_id)).all()
    )
    invalid_player_ids = set(player_ids) - tournament_player_ids
    if invalid_player_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Round players must already be in the tournament roster",
        )


def _unique_player_ids(player_ids: list[uuid.UUID]) -> list[uuid.UUID]:
    return list(dict.fromkeys(player_ids))
