from app.models.audit import AuditLog
from app.models.building import Building, BuildingTechnician, Elevator
from app.models.identity import (
    EmailToken,
    Permission,
    RefreshSession,
    Role,
    RolePermission,
    User,
    UserRole,
)
from app.models.technician import Technician
from app.models.ticket import Ticket, TicketEvent, TicketImage, TicketSequence


def load_models() -> None:
    """Import side-effect: register all SQLAlchemy models with metadata."""


__all__ = [
    "AuditLog",
    "Building",
    "BuildingTechnician",
    "Elevator",
    "EmailToken",
    "Permission",
    "RefreshSession",
    "Role",
    "RolePermission",
    "Technician",
    "Ticket",
    "TicketEvent",
    "TicketImage",
    "TicketSequence",
    "User",
    "UserRole",
]
