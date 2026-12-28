import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.models.entities import Score, ScoreRevision
from app.models.enums import RoundStatus, ScoreChangeSource
from app.schemas.api import ScoreInput
from app.services.score_writes import apply_score_updates, ensure_round_open


class _FakeSession:
    """Stands in for the DB: scalar() answers the 'existing score' lookup."""

    def __init__(self, existing: dict[uuid.UUID, Score] | None = None) -> None:
        self.existing = existing or {}
        self.added: list[object] = []
        self._lookups: list[uuid.UUID] = []

    def expect_lookups(self, hole_ids: list[uuid.UUID]) -> None:
        self._lookups = list(hole_ids)

    def scalar(self, _statement):
        return self.existing.get(self._lookups.pop(0))

    def add(self, item) -> None:
        if getattr(item, "id", None) is None:
            item.id = uuid.uuid4()
        self.added.append(item)

    def flush(self) -> None:
        pass


def _round(hole_ids: list[uuid.UUID]):
    return SimpleNamespace(
        id=uuid.uuid4(),
        status=RoundStatus.OPEN,
        course=SimpleNamespace(holes=[SimpleNamespace(id=hole_id) for hole_id in hole_ids]),
    )


def _apply(db, round_obj, player_id, scores):
    db.expect_lookups([score.hole_id for score in scores])
    return apply_score_updates(
        db,
        round_obj=round_obj,
        player_id=player_id,
        scores=scores,
        changed_by_user_id=player_id,
        change_source=ScoreChangeSource.PLAYER_SAVE,
    )


def test_new_score_is_inserted_with_a_revision() -> None:
    hole_id, player_id = uuid.uuid4(), uuid.uuid4()
    db = _FakeSession()

    revision_ids = _apply(db, _round([hole_id]), player_id, [ScoreInput(hole_id=hole_id, strokes=5)])

    scores = [item for item in db.added if isinstance(item, Score)]
    revisions = [item for item in db.added if isinstance(item, ScoreRevision)]
    assert len(scores) == 1 and scores[0].strokes == 5
    assert len(revisions) == 1
    assert revisions[0].previous_strokes is None and revisions[0].new_strokes == 5
    assert revision_ids == [revisions[0].id]


def test_changed_score_is_updated_and_records_previous_value() -> None:
    hole_id, player_id = uuid.uuid4(), uuid.uuid4()
    existing = Score(id=uuid.uuid4(), hole_id=hole_id, player_id=player_id, strokes=4)
    db = _FakeSession({hole_id: existing})

    _apply(db, _round([hole_id]), player_id, [ScoreInput(hole_id=hole_id, strokes=6)])

    revisions = [item for item in db.added if isinstance(item, ScoreRevision)]
    assert existing.strokes == 6
    assert len(revisions) == 1
    assert revisions[0].previous_strokes == 4 and revisions[0].new_strokes == 6


def test_repeated_save_of_same_value_writes_nothing() -> None:
    hole_id, player_id = uuid.uuid4(), uuid.uuid4()
    existing = Score(id=uuid.uuid4(), hole_id=hole_id, player_id=player_id, strokes=4)
    db = _FakeSession({hole_id: existing})

    revision_ids = _apply(db, _round([hole_id]), player_id, [ScoreInput(hole_id=hole_id, strokes=4)])

    assert revision_ids == []
    assert db.added == []


def test_hole_from_another_course_is_rejected() -> None:
    db = _FakeSession()

    with pytest.raises(HTTPException) as error:
        _apply(db, _round([uuid.uuid4()]), uuid.uuid4(), [ScoreInput(hole_id=uuid.uuid4(), strokes=4)])

    assert error.value.status_code == 422
    assert db.added == []


def test_locked_round_refuses_writes() -> None:
    round_obj = _round([])
    ensure_round_open(round_obj)

    round_obj.status = RoundStatus.LOCKED
    with pytest.raises(HTTPException) as error:
        ensure_round_open(round_obj)
    assert error.value.status_code == 403
