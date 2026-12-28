"""Handicap strokes and Stableford totals for one player on one course."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Course,
    TournamentPlayer,
    User,
)
from app.schemas.api import (
    HoleScorecardResponse,
    ScoreTotals,
)


@dataclass
class PlayerRoundComputed:
    holes: list[HoleScorecardResponse]
    totals: ScoreTotals


def _round_half_up(value: float) -> int:
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _locked_hcp(db: Session, tournament_id: uuid.UUID, player: User) -> float:
    tp = db.scalar(
        select(TournamentPlayer).where(
            TournamentPlayer.tournament_id == tournament_id,
            TournamentPlayer.player_id == player.id,
        )
    )
    return float(tp.hcp) if tp and tp.hcp is not None else float(player.hcp)


def calculate_playing_handicap(player_hcp: float, course: Course) -> int:
    course_par = sum(hole.par for hole in course.holes)
    hole_count = len(course.holes)
    handicap_allowance = 0.95
    round_handicap = float(player_hcp) * (hole_count / 18)
    raw = (round_handicap * (course.slope_rating / 113) + (float(course.course_rating) - course_par)) * handicap_allowance
    return _round_half_up(raw)


def stableford_points(net_to_par: int) -> int:
    if net_to_par <= -4:
        return 6
    if net_to_par == -3:
        return 5
    if net_to_par == -2:
        return 4
    if net_to_par == -1:
        return 3
    if net_to_par == 0:
        return 2
    if net_to_par == 1:
        return 1
    return 0


def handicap_strokes_by_hole(course: Course, player_hcp: float) -> dict[uuid.UUID, int]:
    ordered_holes = sorted(course.holes, key=lambda hole: hole.stroke_index)
    playing_handicap = calculate_playing_handicap(player_hcp, course)
    n = len(ordered_holes)
    stroke_count = abs(playing_handicap)
    base = stroke_count // n if n else 0
    extra = stroke_count % n if n else 0
    direction = 1 if playing_handicap >= 0 else -1
    allocation: dict[uuid.UUID, int] = {}
    for index, hole in enumerate(ordered_holes, start=1):
        if direction > 0:
            receives_extra = index <= extra
        else:
            receives_extra = index > n - extra
        allocation[hole.id] = direction * (base + (1 if receives_extra else 0))
    return allocation


def compute_round_totals(course: Course, player_hcp: float, scores_by_hole: dict[uuid.UUID, int]) -> PlayerRoundComputed:
    handicap_map = handicap_strokes_by_hole(course, player_hcp)
    holes: list[HoleScorecardResponse] = []
    gross_total = 0
    net_total = 0
    official_stableford = 0
    holes_played = 0

    for hole in sorted(course.holes, key=lambda item: item.hole_number):
        gross = scores_by_hole.get(hole.id)
        handicap_strokes = handicap_map.get(hole.id, 0)
        net = gross - handicap_strokes if gross is not None else None
        stableford = stableford_points(net - hole.par) if net is not None else None
        if gross is not None and net is not None and stableford is not None:
            gross_total += gross
            net_total += net
            official_stableford += stableford
            holes_played += 1
        holes.append(
            HoleScorecardResponse(
                hole_id=hole.id,
                hole_number=hole.hole_number,
                par=hole.par,
                stroke_index=hole.stroke_index,
                distance=hole.distance,
                strokes=gross,
                net_strokes=net,
                stableford_points=stableford,
                handicap_strokes=handicap_strokes,
                image_url=hole.image_url,
                pin_lat=hole.pin_lat,
                pin_lng=hole.pin_lng,
            )
        )

    return PlayerRoundComputed(
        holes=holes,
        totals=ScoreTotals(
            gross_strokes=gross_total,
            net_strokes=net_total,
            official_stableford=official_stableford,
            bonus_points=0,
            bonus_adjusted_stableford=official_stableford,
            holes_played=holes_played,
        ),
    )
