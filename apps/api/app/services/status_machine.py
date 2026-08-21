from __future__ import annotations

from fastapi import status

from app.core.constants import ALLOWED_TRANSITIONS
from app.core.errors import AppError


class TicketStatusService:
    def assert_can_transition(self, current: str, target: str) -> None:
        allowed = ALLOWED_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise AppError(
                "INVALID_STATUS_TRANSITION",
                f"Cannot change ticket status from {current} to {target}.",
                status.HTTP_409_CONFLICT,
                {"from": current, "to": target},
            )
