from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ALL_PERMISSIONS, ROLE_ADMIN, ROLE_PERMISSION_MAP, ROLE_TECHNICIAN
from app.core.ids import utcnow
from app.database.base import Base
from app.models import (
    Building,
    Elevator,
    Permission,
    Role,
    RolePermission,
    Technician,
    Ticket,
    TicketSequence,
    User,
    UserRole,
)
from app.security.passwords import hash_password
from app.services.buildings import generate_elevator_code

DEV_PASSWORD = "ElevatorFix!dev"


async def _get_or_create[ModelT: Base](
    session: AsyncSession,
    model: type[ModelT],
    defaults: dict[str, Any] | None = None,
    **lookup: Any,
) -> tuple[ModelT, bool]:
    """Idempotent seed primitive: fetch the row matching `lookup` (which must
    correspond to a unique constraint on `model`), or insert a new one. Safe to
    call repeatedly against an already-populated database."""
    instance = await session.scalar(select(model).filter_by(**lookup))
    if instance is not None:
        return instance, False
    instance = model(**lookup, **(defaults or {}))
    session.add(instance)
    await session.flush()
    return instance, True


# (name, address, co-op name, lat, lng, [(elevator label, floor range), ...])
BUILDINGS = [
    (
        "Marszałkowska Towers",
        "Marszałkowska 10, Warsaw",
        "Śródmieście Housing Co-op",
        52.2297,
        21.0122,
        [("Elevator A", "G-12"), ("Elevator B", "G-12")],
    ),
    (
        "Wola Gardens",
        "Górczewska 22, Warsaw",
        "Wola Residents Co-op",
        52.2370,
        20.9600,
        [("Elevator 1", "G-9")],
    ),
    (
        "Mokotów Court",
        "Puławska 145, Warsaw",
        "Mokotów Housing Co-op",
        52.1850,
        21.0330,
        [("Front Elevator", "G-14"), ("Rear Elevator", "G-14")],
    ),
    (
        "Praga Riverside",
        "Zamoyskiego 8, Warsaw",
        "Praga-Południe Co-op",
        52.2380,
        21.0730,
        [("Elevator A", "G-8")],
    ),
    (
        "Bielany Heights",
        "Marymoncka 34, Warsaw",
        "Bielany Housing Co-op",
        52.2790,
        20.9330,
        [("Elevator 1", "G-11"), ("Elevator 2", "G-11")],
    ),
    (
        "Ochota Residence",
        "Grójecka 130, Warsaw",
        "Ochota Residents Co-op",
        52.2150,
        20.9770,
        [("Elevator A", "G-6")],
    ),
]

TECHNICIANS = [
    ("marek.tech@elevatorfix.local", "Marek Kowalski", 52.2297, 21.0122, "Door mechanisms and control panels"),
    ("ola.tech@elevatorfix.local", "Ola Nowak", 52.2370, 20.9600, "Cabin electrics and lighting"),
    ("piotr.tech@elevatorfix.local", "Piotr Wisniewski", 52.1850, 21.0330, None),
    ("kasia.tech@elevatorfix.local", "Kasia Wojcik", 52.2380, 21.0730, "Noise and vibration diagnostics"),
    ("tomek.tech@elevatorfix.local", "Tomek Kaminski", 52.2790, 20.9330, None),
]


async def seed_database(session: AsyncSession) -> None:
    """Populate reference/demo data. Safe to call on every startup and against
    an already-populated database — every row is looked up by its natural
    unique key before being created."""
    permissions: dict[str, Permission] = {}
    for code, description in ALL_PERMISSIONS:
        perm, _ = await _get_or_create(session, Permission, code=code, defaults={"description": description})
        if perm.description != description:
            perm.description = description
        permissions[code] = perm

    roles: dict[str, Role] = {}
    for name, codes in ROLE_PERMISSION_MAP.items():
        role, _ = await _get_or_create(
            session, Role, name=name, defaults={"description": name.replace("_", " ").title()}
        )
        roles[name] = role
        for code in codes:
            await _get_or_create(session, RolePermission, role_id=role.id, permission_id=permissions[code].id)

    # Argon2 hashing is deliberately expensive — hash the shared dev password
    # once and reuse the digest instead of re-hashing per seeded account (this
    # seed also runs on every test's DB setup).
    dev_password_hash = hash_password(DEV_PASSWORD)

    async def get_or_create_user(email: str, name: str, role_name: str) -> User:
        user, _ = await _get_or_create(
            session,
            User,
            email=email,
            defaults={"password_hash": dev_password_hash, "full_name": name},
        )
        await _get_or_create(session, UserRole, user_id=user.id, role_id=roles[role_name].id)
        return user

    await get_or_create_user("admin@elevatorfix.local", "Sofia Admin", ROLE_ADMIN)

    for email, name, lat, lng, specialty in TECHNICIANS:
        user = await get_or_create_user(email, name, ROLE_TECHNICIAN)
        await _get_or_create(
            session,
            Technician,
            user_id=user.id,
            defaults={"latitude": lat, "longitude": lng, "specialty": specialty},
        )

    buildings: list[Building] = []
    for name, address, co_op_name, lat, lng, elevators in BUILDINGS:
        building, _ = await _get_or_create(
            session,
            Building,
            name=name,
            defaults={"address": address, "co_op_name": co_op_name, "latitude": lat, "longitude": lng},
        )
        buildings.append(building)
        for label, floor_range in elevators:
            code = await generate_elevator_code(session)
            await _get_or_create(
                session,
                Elevator,
                building_id=building.id,
                label=label,
                defaults={"floor_range": floor_range, "code": code},
            )

    first_building = buildings[0]
    first_elevator = await session.scalar(select(Elevator).where(Elevator.building_id == first_building.id))
    await _get_or_create(
        session,
        Ticket,
        public_number="EL-2026-000001",
        defaults={
            "status": "RESOLVED",
            "report_type": "NORMAL",
            "issue_type": "DOOR_NOT_CLOSING",
            "description": "Cabin door was sticking on the way out — technician adjusted the mechanism.",
            "building_id": first_building.id,
            "elevator_id": first_elevator.id,
            "resolved_at": utcnow(),
        },
    )

    await _get_or_create(session, TicketSequence, year=utcnow().year, defaults={"last_value": 1})


async def _run() -> None:
    from app.database.session import SessionLocal

    async with SessionLocal() as session:
        await seed_database(session)
        await session.commit()


if __name__ == "__main__":
    import asyncio

    asyncio.run(_run())
