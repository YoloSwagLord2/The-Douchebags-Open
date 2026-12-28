import uuid

import pytest
from fastapi import HTTPException

from app.api.routes.admin.players import ensure_admin_remains
from app.models.entities import User
from app.models.enums import UserRole


class _AdminSession:
    def __init__(self, admin_ids):
        self.admin_ids = admin_ids

    def scalars(self, _statement):
        return self

    def all(self):
        return self.admin_ids


def _admin() -> User:
    return User(id=uuid.uuid4(), role=UserRole.ADMIN, is_active=True)


@pytest.mark.parametrize(("role", "is_active"), [(UserRole.PLAYER, True), (UserRole.ADMIN, False)])
def test_last_active_admin_cannot_be_removed(role, is_active) -> None:
    admin = _admin()
    with pytest.raises(HTTPException) as error:
        ensure_admin_remains(_AdminSession([admin.id]), admin, role=role, is_active=is_active)
    assert error.value.status_code == 409


def test_admin_can_be_removed_while_another_remains() -> None:
    admin = _admin()
    ensure_admin_remains(_AdminSession([admin.id, uuid.uuid4()]), admin, role=UserRole.ADMIN, is_active=False)


def test_other_changes_to_the_last_admin_are_allowed() -> None:
    admin = _admin()
    ensure_admin_remains(_AdminSession([admin.id]), admin, role=UserRole.ADMIN, is_active=True)
