from app.core.constants import (
    STATUS_ASSIGNED,
    STATUS_CLOSED,
    STATUS_ON_SITE,
    STATUS_QUEUED,
    STATUS_RESOLVED,
)
from app.core.errors import AppError
from app.services.status_machine import TicketStatusService


def test_allowed_transition_does_not_raise():
    service = TicketStatusService()
    service.assert_can_transition(STATUS_ASSIGNED, STATUS_ON_SITE)
    service.assert_can_transition(STATUS_ON_SITE, STATUS_RESOLVED)
    service.assert_can_transition(STATUS_QUEUED, STATUS_ASSIGNED)


def test_illegal_transition_raises():
    service = TicketStatusService()
    try:
        service.assert_can_transition(STATUS_RESOLVED, STATUS_ASSIGNED)
        assert False, "should have raised"
    except AppError as exc:
        assert exc.code == "INVALID_STATUS_TRANSITION"


def test_closed_and_cancelled_are_terminal():
    service = TicketStatusService()
    for target in (STATUS_CLOSED, STATUS_ASSIGNED, STATUS_RESOLVED):
        try:
            service.assert_can_transition(STATUS_CLOSED, target)
            assert False, "should have raised"
        except AppError:
            pass
