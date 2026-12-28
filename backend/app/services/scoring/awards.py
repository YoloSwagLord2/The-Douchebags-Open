"""Granting and revoking bonus awards and achievement events after score changes and at round close."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    AchievementEvent,
    AchievementRule,
    BonusAward,
    BonusRule,
    Course,
    Round,
    Score,
    ScoreRevision,
    User,
)
from app.models.enums import (
    BonusAwardTiming,
    BonusRepeatLimit,
    BonusWinnerSelection,
    NotificationSourceType,
    NotificationType,
    ScopeType,
    ScoreChangeSource,
)
from app.schemas.api import (
    LeaderboardEntry,
)
from app.services.notifications import create_notification
from app.services.rules import evaluate_rule
from app.services.scoring.context import _build_context
from app.services.scoring.leaderboards import apply_positions, build_round_leaderboard
from app.services.scoring.rounds import _players_for_round


def _notification_for_bonus(db: Session, award: BonusAward) -> None:
    rule_name = award.bonus_rule.name if award.bonus_rule else award.manual_title or "Manual bonus"
    if _bonus_logical_key_has_history(db, award.bonus_rule_id, award.logical_key, exclude_award_id=award.id):
        return
    create_notification(
        db,
        title=f"Bonus unlocked: {rule_name}",
        body=award.message_snapshot,
        recipients=[award.player_id],
        notification_type=NotificationType.BONUS,
        source_type=NotificationSourceType.BONUS_AWARD,
        source_id=award.id,
    )


def _notification_for_achievement(db: Session, event: AchievementEvent) -> None:
    create_notification(
        db,
        title=event.title_snapshot,
        body=event.message_snapshot,
        recipients=[event.player_id],
        notification_type=NotificationType.ACHIEVEMENT,
        source_type=NotificationSourceType.ACHIEVEMENT_EVENT,
        source_id=event.id,
    )


def _replay_scope_revisions(
    db: Session, rounds: list[Round]
) -> list[ScoreRevision]:
    round_ids = [round_obj.id for round_obj in rounds]
    _backfill_missing_score_revisions(db, round_ids)
    revisions = db.scalars(
        select(ScoreRevision)
        .where(ScoreRevision.round_id.in_(round_ids))
        .order_by(ScoreRevision.created_at.asc(), ScoreRevision.id.asc())
    ).all()
    return revisions


def _backfill_missing_score_revisions(db: Session, round_ids: list[uuid.UUID]) -> None:
    if not round_ids:
        return
    missing_revision_scores = db.scalars(
        select(Score)
        .outerjoin(ScoreRevision, ScoreRevision.score_id == Score.id)
        .where(Score.round_id.in_(round_ids), ScoreRevision.id.is_(None))
    ).all()
    for score in missing_revision_scores:
        db.add(
            ScoreRevision(
                score_id=score.id,
                round_id=score.round_id,
                player_id=score.player_id,
                hole_id=score.hole_id,
                previous_strokes=None,
                new_strokes=score.strokes,
                change_source=ScoreChangeSource.SYSTEM_RECOMPUTE,
                changed_by_user_id=score.updated_by_user_id,
                created_at=score.updated_at or score.created_at or datetime.now(timezone.utc),
            )
        )
    if missing_revision_scores:
        db.flush()


def _bonus_revision_can_trigger(rule: BonusRule, revision: ScoreRevision) -> bool:
    rule_started_at = rule.updated_at or rule.created_at
    return not rule_started_at or revision.created_at > rule_started_at


def _rule_award_timing(rule: BonusRule) -> BonusAwardTiming:
    return rule.award_timing or BonusAwardTiming.LIVE


def _rule_repeat_limit(rule: BonusRule) -> BonusRepeatLimit:
    return rule.repeat_limit or BonusRepeatLimit.EVERY_QUALIFYING_EVENT


def _rule_winner_selection(rule: BonusRule) -> BonusWinnerSelection:
    return rule.winner_selection or BonusWinnerSelection.ALL_MATCHING


def _rule_reset_cycle(rule: BonusRule) -> int:
    return rule.reset_cycle or 1


def _bonus_logical_key_for_revision(rule: BonusRule, revision: ScoreRevision) -> str:
    reset_cycle = _rule_reset_cycle(rule)
    repeat_limit = _rule_repeat_limit(rule)
    if repeat_limit == BonusRepeatLimit.ONE_BATCH_UNTIL_RESET:
        return f"live:rule:{rule.id}:cycle:{reset_cycle}"
    if repeat_limit == BonusRepeatLimit.ONCE_PER_PLAYER_UNTIL_RESET:
        return f"live:rule:{rule.id}:player:{revision.player_id}:cycle:{reset_cycle}"
    if repeat_limit == BonusRepeatLimit.ONCE_PER_PLAYER_PER_ROUND:
        return f"live:rule:{rule.id}:round:{revision.round_id}:player:{revision.player_id}:cycle:{reset_cycle}"
    return f"live:rule:{rule.id}:revision:{revision.id}:cycle:{reset_cycle}"


def _bonus_logical_key_for_round_close(rule: BonusRule, round_id: uuid.UUID, player_id: uuid.UUID) -> str:
    return f"close:rule:{rule.id}:round:{round_id}:player:{player_id}:cycle:{_rule_reset_cycle(rule)}"


def _bonus_logical_key_has_history(
    db: Session,
    rule_id: uuid.UUID | None,
    logical_key: str,
    *,
    exclude_award_id: uuid.UUID | None = None,
) -> bool:
    statement = select(BonusAward.id).where(BonusAward.logical_key == logical_key)
    statement = statement.where(BonusAward.bonus_rule_id.is_(None) if rule_id is None else BonusAward.bonus_rule_id == rule_id)
    if exclude_award_id is not None:
        statement = statement.where(BonusAward.id != exclude_award_id)
    return db.scalar(statement.limit(1)) is not None


def _round_close_award_allowed(
    db: Session,
    rule: BonusRule,
    *,
    round_id: uuid.UUID,
    player_id: uuid.UUID,
) -> bool:
    reset_cycle = _rule_reset_cycle(rule)
    repeat_limit = _rule_repeat_limit(rule)
    if repeat_limit == BonusRepeatLimit.ONE_BATCH_UNTIL_RESET:
        other_round_award = db.scalar(
            select(BonusAward.id).where(
                BonusAward.bonus_rule_id == rule.id,
                BonusAward.reset_cycle == reset_cycle,
                BonusAward.award_timing_snapshot == BonusAwardTiming.ROUND_CLOSE,
                BonusAward.round_id != round_id,
            ).limit(1)
        )
        return other_round_award is None
    if repeat_limit == BonusRepeatLimit.ONCE_PER_PLAYER_UNTIL_RESET:
        other_round_award = db.scalar(
            select(BonusAward.id).where(
                BonusAward.bonus_rule_id == rule.id,
                BonusAward.player_id == player_id,
                BonusAward.reset_cycle == reset_cycle,
                BonusAward.award_timing_snapshot == BonusAwardTiming.ROUND_CLOSE,
                BonusAward.round_id != round_id,
            ).limit(1)
        )
        return other_round_award is None
    return True


def _update_bonus_award_snapshot(award: BonusAward, rule: BonusRule) -> None:
    award.points_snapshot = rule.points
    award.message_snapshot = rule.winner_message
    award.animation_preset_snapshot = rule.animation_preset
    award.animation_lottie_url_snapshot = rule.animation_lottie_url


def _score_state_for_rounds(db: Session, round_ids: list[uuid.UUID]) -> dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], int]:
    if not round_ids:
        return {}
    scores = db.scalars(select(Score).where(Score.round_id.in_(round_ids))).all()
    return {(score.round_id, score.player_id, score.hole_id): score.strokes for score in scores}


def _latest_revision_lookup(db: Session, round_ids: list[uuid.UUID]) -> dict[tuple[uuid.UUID, uuid.UUID], ScoreRevision]:
    revisions = db.scalars(
        select(ScoreRevision)
        .where(ScoreRevision.round_id.in_(round_ids))
        .order_by(ScoreRevision.created_at.asc(), ScoreRevision.id.asc())
    ).all()
    latest: dict[tuple[uuid.UUID, uuid.UUID], ScoreRevision] = {}
    for revision in revisions:
        latest[(revision.round_id, revision.player_id)] = revision
    return latest


def _round_snapshot_entries(db: Session, round_obj: Round) -> list[LeaderboardEntry]:
    entries = build_round_leaderboard(db, round_obj, include_round_close_awards=False)
    return apply_positions(entries, mode="bonus")


def _select_ranked_round_close_winners(rule: BonusRule, entries: list[LeaderboardEntry]) -> set[uuid.UUID]:
    if not entries:
        return set()
    selection = _rule_winner_selection(rule)
    if selection == BonusWinnerSelection.TOP_X:
        count = rule.winner_selection_count or 1
        return {entry.player_id for entry in entries if entry.bonus_position <= count}
    if selection == BonusWinnerSelection.BOTTOM_X:
        count = rule.winner_selection_count or 1
        selected_positions = set(sorted({entry.bonus_position for entry in entries}, reverse=True)[:count])
        return {entry.player_id for entry in entries if entry.bonus_position in selected_positions}
    if selection == BonusWinnerSelection.TOP_HALF:
        target_count = (len(entries) + 1) // 2
        boundary_position = entries[target_count - 1].bonus_position
        return {entry.player_id for entry in entries if entry.bonus_position <= boundary_position}
    if selection == BonusWinnerSelection.BOTTOM_HALF:
        target_count = (len(entries) + 1) // 2
        boundary_index = max(len(entries) - target_count, 0)
        boundary_position = entries[boundary_index].bonus_position
        return {entry.player_id for entry in entries if entry.bonus_position >= boundary_position}
    return {entry.player_id for entry in entries}


def _context_for_round_close_player(
    db: Session,
    round_obj: Round,
    player: User,
    score_state: dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], int],
    player_lookup: dict[uuid.UUID, User],
    rounds_by_tournament: dict[uuid.UUID, list[Round]],
    latest_revisions: dict[tuple[uuid.UUID, uuid.UUID], ScoreRevision],
) -> dict[str, Any] | None:
    revision = latest_revisions.get((round_obj.id, player.id))
    if revision is None:
        scored_holes = [
            hole
            for hole in sorted(round_obj.course.holes, key=lambda item: item.hole_number)
            if (round_obj.id, player.id, hole.id) in score_state
        ]
        if not scored_holes:
            return None
        hole = scored_holes[-1]
        revision = ScoreRevision(
            id=uuid.uuid4(),
            score_id=uuid.uuid4(),
            round_id=round_obj.id,
            player_id=player.id,
            hole_id=hole.id,
            previous_strokes=None,
            new_strokes=score_state[(round_obj.id, player.id, hole.id)],
            change_source=ScoreChangeSource.SYSTEM_RECOMPUTE,
            changed_by_user_id=player.id,
            created_at=round_obj.locked_at or datetime.now(timezone.utc),
        )
    return _build_context(db, round_obj, revision, score_state, player_lookup, rounds_by_tournament)


def recompute_bonus_rules(
    db: Session,
    *,
    tournament_id: uuid.UUID,
    round_id: uuid.UUID | None = None,
) -> None:
    rounds = db.scalars(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes), joinedload(Round.tournament))
        .where(Round.tournament_id == tournament_id)
        .order_by(Round.round_number.asc())
    ).unique().all()
    rounds_by_id = {item.id: item for item in rounds}
    rounds_by_tournament = {tournament_id: rounds}
    player_lookup = {player.id: player for player in db.scalars(select(User)).all()}

    revisions = _replay_scope_revisions(db, rounds)
    round_rules = db.scalars(
        select(BonusRule).where(
            BonusRule.scope_type == ScopeType.ROUND,
            BonusRule.round_id == round_id,
            BonusRule.award_timing == BonusAwardTiming.LIVE,
        )
    ).all() if round_id else []
    tournament_rules = db.scalars(
        select(BonusRule).where(
            BonusRule.scope_type == ScopeType.TOURNAMENT,
            BonusRule.tournament_id == tournament_id,
            BonusRule.award_timing == BonusAwardTiming.LIVE,
        )
    ).all()

    for rule in [*round_rules, *tournament_rules]:
        existing_active = db.scalars(
            select(BonusAward)
            .options(joinedload(BonusAward.bonus_rule))
            .where(BonusAward.bonus_rule_id == rule.id, BonusAward.revoked_at.is_(None))
        ).all()
        existing_by_logical = {award.logical_key: award for award in existing_active}

        if not rule.enabled:
            for award in existing_active:
                award.revoked_at = datetime.now(timezone.utc)
                award.revoked_reason = "Rule disabled"
            continue

        state: dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], int] = {}
        desired_logical_keys: set[str] = set()
        for revision in revisions:
            current_round = rounds_by_id[revision.round_id]
            if rule.scope_type == ScopeType.ROUND and current_round.id != rule.round_id:
                state[(revision.round_id, revision.player_id, revision.hole_id)] = revision.new_strokes
                continue

            state[(revision.round_id, revision.player_id, revision.hole_id)] = revision.new_strokes
            if not _bonus_revision_can_trigger(rule, revision):
                continue
            context = _build_context(db, current_round, revision, state, player_lookup, rounds_by_tournament)
            if evaluate_rule(rule.definition_jsonb, context):
                occurrence_key = str(revision.id)
                logical_key = _bonus_logical_key_for_revision(rule, revision)
                desired_logical_keys.add(logical_key)
                if logical_key in existing_by_logical:
                    award = existing_by_logical[logical_key]
                    _update_bonus_award_snapshot(award, rule)
                    continue
                award = BonusAward(
                    bonus_rule_id=rule.id,
                    player_id=revision.player_id,
                    round_id=revision.round_id,
                    tournament_id=current_round.tournament_id,
                    trigger_score_revision_id=revision.id,
                    occurrence_key=occurrence_key,
                    logical_key=logical_key,
                    reset_cycle=_rule_reset_cycle(rule),
                    award_timing_snapshot=BonusAwardTiming.LIVE,
                    points_snapshot=rule.points,
                    message_snapshot=rule.winner_message,
                    animation_preset_snapshot=rule.animation_preset,
                    animation_lottie_url_snapshot=rule.animation_lottie_url,
                    awarded_at=revision.created_at,
                )
                db.add(award)
                db.flush()
                award.bonus_rule = rule
                _notification_for_bonus(db, award)
        for logical_key, award in existing_by_logical.items():
            if logical_key not in desired_logical_keys:
                award.revoked_at = datetime.now(timezone.utc)
                award.revoked_reason = "No longer qualified"


def revoke_round_close_bonus_awards(db: Session, round_obj: Round, *, reason: str = "Round unlocked") -> int:
    now = datetime.now(timezone.utc)
    awards = db.scalars(
        select(BonusAward)
        .join(BonusRule, BonusRule.id == BonusAward.bonus_rule_id)
        .where(
            BonusAward.round_id == round_obj.id,
            BonusAward.revoked_at.is_(None),
            BonusAward.award_timing_snapshot == BonusAwardTiming.ROUND_CLOSE,
        )
    ).all()
    for award in awards:
        award.revoked_at = now
        award.revoked_reason = reason
    return len(awards)


def award_round_close_bonus_rules(db: Session, round_obj: Round) -> None:
    revoke_round_close_bonus_awards(db, round_obj, reason="Round close recompute")
    rounds = db.scalars(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes), joinedload(Round.tournament))
        .where(Round.tournament_id == round_obj.tournament_id)
        .order_by(Round.round_number.asc())
    ).unique().all()
    rounds_by_tournament = {round_obj.tournament_id: rounds}
    round_ids = [item.id for item in rounds]
    score_state = _score_state_for_rounds(db, round_ids)
    latest_revisions = _latest_revision_lookup(db, round_ids)
    player_lookup = {player.id: player for player in db.scalars(select(User)).all()}
    roster_players = _players_for_round(db, round_obj)
    roster_players_by_id = {player.id: player for player in roster_players}
    snapshot_entries = _round_snapshot_entries(db, round_obj)
    snapshot_entry_ids = {entry.player_id for entry in snapshot_entries}

    round_rules = db.scalars(
        select(BonusRule).where(
            BonusRule.scope_type == ScopeType.ROUND,
            BonusRule.round_id == round_obj.id,
            BonusRule.award_timing == BonusAwardTiming.ROUND_CLOSE,
        )
    ).all()
    tournament_rules = db.scalars(
        select(BonusRule).where(
            BonusRule.scope_type == ScopeType.TOURNAMENT,
            BonusRule.tournament_id == round_obj.tournament_id,
            BonusRule.award_timing == BonusAwardTiming.ROUND_CLOSE,
        )
    ).all()

    for rule in [*round_rules, *tournament_rules]:
        if not rule.enabled:
            continue

        matching_player_ids: set[uuid.UUID] = set()
        for player in roster_players:
            context = _context_for_round_close_player(
                db,
                round_obj,
                player,
                score_state,
                player_lookup,
                rounds_by_tournament,
                latest_revisions,
            )
            if context is not None and evaluate_rule(rule.definition_jsonb, context):
                matching_player_ids.add(player.id)

        if _rule_winner_selection(rule) == BonusWinnerSelection.ALL_MATCHING:
            winner_ids = matching_player_ids
        else:
            filtered_entries = [entry for entry in snapshot_entries if entry.player_id in matching_player_ids]
            winner_ids = _select_ranked_round_close_winners(rule, filtered_entries)

        for player_id in winner_ids & snapshot_entry_ids:
            player = roster_players_by_id.get(player_id)
            if player is None:
                continue
            if not _round_close_award_allowed(db, rule, round_id=round_obj.id, player_id=player_id):
                continue
            logical_key = _bonus_logical_key_for_round_close(rule, round_obj.id, player_id)
            existing_active = db.scalar(
                select(BonusAward).where(
                    BonusAward.bonus_rule_id == rule.id,
                    BonusAward.logical_key == logical_key,
                    BonusAward.revoked_at.is_(None),
                )
            )
            if existing_active:
                _update_bonus_award_snapshot(existing_active, rule)
                continue
            award = BonusAward(
                bonus_rule_id=rule.id,
                player_id=player_id,
                round_id=round_obj.id,
                tournament_id=round_obj.tournament_id,
                trigger_score_revision_id=None,
                occurrence_key=f"close:{round_obj.id}:{player_id}:{_rule_reset_cycle(rule)}",
                logical_key=logical_key,
                reset_cycle=_rule_reset_cycle(rule),
                award_timing_snapshot=BonusAwardTiming.ROUND_CLOSE,
                points_snapshot=rule.points,
                message_snapshot=rule.winner_message,
                animation_preset_snapshot=rule.animation_preset,
                animation_lottie_url_snapshot=rule.animation_lottie_url,
                awarded_at=round_obj.locked_at or datetime.now(timezone.utc),
            )
            db.add(award)
            db.flush()
            award.bonus_rule = rule
            _notification_for_bonus(db, award)


def recompute_achievement_rules(
    db: Session,
    *,
    tournament_id: uuid.UUID,
    round_id: uuid.UUID | None = None,
) -> None:
    rounds = db.scalars(
        select(Round)
        .options(joinedload(Round.course).joinedload(Course.holes), joinedload(Round.tournament))
        .where(Round.tournament_id == tournament_id)
        .order_by(Round.round_number.asc())
    ).unique().all()
    rounds_by_id = {item.id: item for item in rounds}
    rounds_by_tournament = {tournament_id: rounds}
    player_lookup = {player.id: player for player in db.scalars(select(User)).all()}

    revisions = _replay_scope_revisions(db, rounds)
    round_rules = db.scalars(
        select(AchievementRule).where(AchievementRule.scope_type == ScopeType.ROUND, AchievementRule.round_id == round_id)
    ).all() if round_id else []
    tournament_rules = db.scalars(
        select(AchievementRule).where(
            AchievementRule.scope_type == ScopeType.TOURNAMENT,
            AchievementRule.tournament_id == tournament_id,
        )
    ).all()

    rules = [*round_rules, *tournament_rules]
    for rule in rules:
        existing_active = db.scalars(
            select(AchievementEvent).where(AchievementEvent.achievement_rule_id == rule.id, AchievementEvent.revoked_at.is_(None))
        ).all()
        existing_by_occurrence = {event.occurrence_key: event for event in existing_active}

        if not rule.enabled:
            for event in existing_active:
                event.revoked_at = datetime.now(timezone.utc)
                event.revoked_reason = "Rule disabled"
            continue

        state: dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], int] = {}
        desired_occurrences: set[str] = set()
        for revision in revisions:
            current_round = rounds_by_id[revision.round_id]
            if rule.scope_type == ScopeType.ROUND and current_round.id != rule.round_id:
                state[(revision.round_id, revision.player_id, revision.hole_id)] = revision.new_strokes
                continue

            state[(revision.round_id, revision.player_id, revision.hole_id)] = revision.new_strokes
            context = _build_context(db, current_round, revision, state, player_lookup, rounds_by_tournament)
            if evaluate_rule(rule.definition_jsonb, context):
                player_name = player_lookup[revision.player_id].name
                occurrence_key = str(revision.id)
                desired_occurrences.add(occurrence_key)
                if occurrence_key in existing_by_occurrence:
                    continue
                title = rule.title_template.format_map(defaultdict(str, context | {"player_name": player_name}))
                message = rule.message_template.format_map(defaultdict(str, context | {"player_name": player_name}))
                event = AchievementEvent(
                    achievement_rule_id=rule.id,
                    player_id=revision.player_id,
                    round_id=current_round.id,
                    tournament_id=current_round.tournament_id,
                    trigger_score_revision_id=revision.id,
                    occurrence_key=occurrence_key,
                    title_snapshot=title,
                    message_snapshot=message,
                    icon_snapshot=rule.icon_preset,
                    triggered_at=revision.created_at,
                )
                db.add(event)
                db.flush()
                event.achievement_rule = rule
                _notification_for_achievement(db, event)
        for occurrence_key, event in existing_by_occurrence.items():
            if occurrence_key not in desired_occurrences:
                event.revoked_at = datetime.now(timezone.utc)
                event.revoked_reason = "No longer qualified"
