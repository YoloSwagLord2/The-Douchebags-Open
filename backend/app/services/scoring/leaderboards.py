"""Round and tournament standings, positions, and bonus point totals."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    BonusAward,
    BonusRule,
    Course,
    Round,
    Tournament,
)
from app.models.enums import (
    BonusAwardTiming,
    ScopeType,
)
from app.schemas.api import (
    LeaderboardEntry,
    PlayerRoundResult,
    RoundSummaryItem,
    TournamentOverviewEntry,
    TournamentOverviewResponse,
)
from app.services.scoring.rounds import (
    _players_for_round,
    _round_roster_maps,
    get_player_scores,
)
from app.services.scoring.totals import _locked_hcp, compute_round_totals
from app.utils.serializers import media_url


def get_active_bonus_points_for_round(
    db: Session,
    *,
    player_id: uuid.UUID,
    round_id: uuid.UUID,
    tournament_id: uuid.UUID,
    include_round_close_awards: bool = True,
) -> int:
    timing_values = [BonusAwardTiming.LIVE]
    if include_round_close_awards:
        timing_values.append(BonusAwardTiming.ROUND_CLOSE)
    awards = db.scalars(
        select(BonusAward)
        .outerjoin(BonusRule, BonusRule.id == BonusAward.bonus_rule_id)
        .where(
            BonusAward.player_id == player_id,
            BonusAward.revoked_at.is_(None),
            BonusAward.award_timing_snapshot.in_(timing_values),
            (
                (BonusAward.award_timing_snapshot != BonusAwardTiming.ROUND_CLOSE)
                | (BonusAward.round_id == round_id)
            ),
            (
                ((BonusRule.scope_type == ScopeType.ROUND) & (BonusRule.round_id == round_id))
                | ((BonusRule.scope_type == ScopeType.TOURNAMENT) & (BonusRule.tournament_id == tournament_id))
                | ((BonusAward.bonus_rule_id.is_(None)) & (BonusAward.round_id == round_id))
            ),
        )
    ).all()
    return sum(award.points_snapshot for award in awards)


def get_active_bonus_points_for_tournament(db: Session, *, player_id: uuid.UUID, tournament_id: uuid.UUID) -> int:
    tournament_round_ids = db.scalars(select(Round.id).where(Round.tournament_id == tournament_id)).all()
    awards = db.scalars(
        select(BonusAward)
        .outerjoin(BonusRule, BonusRule.id == BonusAward.bonus_rule_id)
        .where(
            BonusAward.player_id == player_id,
            BonusAward.revoked_at.is_(None),
            (
                ((BonusRule.scope_type == ScopeType.ROUND) & (BonusRule.round_id.in_(tournament_round_ids)))
                | ((BonusRule.scope_type == ScopeType.TOURNAMENT) & (BonusRule.tournament_id == tournament_id))
                | ((BonusAward.bonus_rule_id.is_(None)) & (BonusAward.tournament_id == tournament_id))
            ),
        )
    ).all()
    return sum(award.points_snapshot for award in awards)


def build_round_leaderboard(
    db: Session,
    round_obj: Round,
    *,
    include_round_close_awards: bool = True,
) -> list[LeaderboardEntry]:
    roster_players = _players_for_round(db, round_obj)

    official_entries: list[LeaderboardEntry] = []
    for player in roster_players:
        scores = get_player_scores(db, round_obj.id, player.id)
        computed = compute_round_totals(round_obj.course, _locked_hcp(db, round_obj.tournament_id, player), scores)
        bonus_points = get_active_bonus_points_for_round(
            db,
            player_id=player.id,
            round_id=round_obj.id,
            tournament_id=round_obj.tournament_id,
            include_round_close_awards=include_round_close_awards,
        )
        official_entries.append(
            LeaderboardEntry(
                player_id=player.id,
                player_name=player.name,
                avatar_url=media_url(player.photo_avatar_path),
                feature_photo_url=media_url(player.photo_feature_path),
                holes_played=computed.totals.holes_played,
                gross_strokes=computed.totals.gross_strokes,
                net_strokes=computed.totals.net_strokes,
                official_stableford=computed.totals.official_stableford,
                bonus_points=bonus_points,
                bonus_adjusted_stableford=computed.totals.official_stableford + bonus_points,
                official_position=0,
                bonus_position=0,
            )
        )
    return official_entries


def build_tournament_leaderboard(db: Session, tournament_id: uuid.UUID) -> tuple[Any, list[LeaderboardEntry]]:
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id))
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    rounds = db.scalars(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes), joinedload(Round.tournament))
        .where(Round.tournament_id == tournament_id)
        .order_by(Round.round_number.asc())
    ).unique().all()
    if not rounds:
        return tournament, []
    players_by_round, player_ids_by_round = _round_roster_maps(db, rounds)
    roster_players_by_id = {player.id: player for players in players_by_round.values() for player in players}
    roster_players = sorted(roster_players_by_id.values(), key=lambda player: player.name)

    entries: list[LeaderboardEntry] = []
    for player in roster_players:
        gross_total = 0
        net_total = 0
        official_stableford = 0
        holes_played = 0
        for round_obj in rounds:
            if player.id not in player_ids_by_round[round_obj.id]:
                continue
            scores = get_player_scores(db, round_obj.id, player.id)
            computed = compute_round_totals(round_obj.course, _locked_hcp(db, tournament_id, player), scores)
            gross_total += computed.totals.gross_strokes
            net_total += computed.totals.net_strokes
            official_stableford += computed.totals.official_stableford
            holes_played += computed.totals.holes_played
        bonus_points = get_active_bonus_points_for_tournament(db, player_id=player.id, tournament_id=tournament_id)
        entries.append(
            LeaderboardEntry(
                player_id=player.id,
                player_name=player.name,
                avatar_url=media_url(player.photo_avatar_path),
                feature_photo_url=media_url(player.photo_feature_path),
                holes_played=holes_played,
                gross_strokes=gross_total,
                net_strokes=net_total,
                official_stableford=official_stableford,
                bonus_points=bonus_points,
                bonus_adjusted_stableford=official_stableford + bonus_points,
                official_position=0,
                bonus_position=0,
            )
        )
    return tournament, entries


def apply_positions(entries: list[LeaderboardEntry], *, mode: str) -> list[LeaderboardEntry]:
    if mode == "official":
        entries.sort(
            key=lambda item: (
                -item.official_stableford,
                item.net_strokes,
                item.gross_strokes,
                item.player_name.lower(),
            )
        )
        previous_key = None
        position = 0
        for index, entry in enumerate(entries, start=1):
            key = (entry.official_stableford, entry.net_strokes, entry.gross_strokes)
            if key != previous_key:
                position = index
                previous_key = key
            entry.official_position = position
        return entries

    entries.sort(
        key=lambda item: (
            -item.bonus_adjusted_stableford,
            -item.official_stableford,
            item.net_strokes,
            item.gross_strokes,
            item.player_name.lower(),
        )
    )
    previous_key = None
    position = 0
    for index, entry in enumerate(entries, start=1):
        key = (
            entry.bonus_adjusted_stableford,
            entry.official_stableford,
            entry.net_strokes,
            entry.gross_strokes,
        )
        if key != previous_key:
            position = index
            previous_key = key
        entry.bonus_position = position
    return entries


def build_tournament_overview(db: Session, tournament_id: uuid.UUID) -> TournamentOverviewResponse:
    tournament = db.scalar(select(Tournament).where(Tournament.id == tournament_id))
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")

    rounds = db.scalars(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes))
        .where(Round.tournament_id == tournament_id)
        .order_by(Round.round_number.asc())
    ).unique().all()

    round_summaries = [
        RoundSummaryItem(id=r.id, round_number=r.round_number, name=r.name, date=r.date, course_name=r.course.name, status=r.status)
        for r in rounds
    ]

    players_by_round, player_ids_by_round = _round_roster_maps(db, rounds)
    roster_players_by_id = {player.id: player for players in players_by_round.values() for player in players}
    roster_players = sorted(roster_players_by_id.values(), key=lambda player: player.name)

    entries: list[TournamentOverviewEntry] = []
    for player in roster_players:
        round_results: list[PlayerRoundResult] = []
        total_stableford = 0
        total_holes_played = 0
        for round_obj in rounds:
            if player.id not in player_ids_by_round[round_obj.id]:
                round_results.append(PlayerRoundResult(round_id=round_obj.id, holes_played=0, stableford=0))
                continue
            scores = get_player_scores(db, round_obj.id, player.id)
            computed = compute_round_totals(round_obj.course, _locked_hcp(db, tournament_id, player), scores)
            round_results.append(PlayerRoundResult(
                round_id=round_obj.id,
                holes_played=computed.totals.holes_played,
                stableford=computed.totals.official_stableford,
            ))
            total_stableford += computed.totals.official_stableford
            total_holes_played += computed.totals.holes_played
        entries.append(TournamentOverviewEntry(
            player_id=player.id,
            player_name=player.name,
            avatar_url=media_url(player.photo_avatar_path),
            round_results=round_results,
            total_stableford=total_stableford,
            total_holes_played=total_holes_played,
        ))

    entries.sort(key=lambda e: -e.total_stableford)

    return TournamentOverviewResponse(
        tournament_id=tournament.id,
        tournament_name=tournament.name,
        rounds=round_summaries,
        entries=entries,
    )
