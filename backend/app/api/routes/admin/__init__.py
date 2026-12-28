"""Admin API. Each resource has its own module; they share the /admin prefix."""

from fastapi import APIRouter

from app.api.routes.admin import (
    achievement_rules,
    appearance,
    bonus_rules,
    courses,
    notifications,
    players,
    rounds,
    tournaments,
)

router = APIRouter(prefix="/admin", tags=["admin"])
# The order is the order routes are matched in; keep it.
router.include_router(appearance.router)
router.include_router(players.router)
router.include_router(courses.router)
router.include_router(tournaments.router)
router.include_router(rounds.router)
router.include_router(bonus_rules.router)
router.include_router(achievement_rules.router)
router.include_router(notifications.router)
