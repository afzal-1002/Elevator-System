from __future__ import annotations

import secrets
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import AppError
from app.core.geo import haversine_meters
from app.models import Building, BuildingTechnician, Elevator, Technician
from app.services.audit import AuditService


async def generate_elevator_code(session: AsyncSession) -> str:
    """A short, unique, human-typeable id for one elevator — printed under
    its QR codes on the in-cabin poster. 4 numeric digits is plenty of
    headroom for how many elevators this system will ever have, and short
    enough that a resident who can't scan the code can just type it in."""
    for _ in range(20):
        candidate = f"{secrets.randbelow(10000):04d}"
        existing = await session.scalar(select(Elevator).where(Elevator.code == candidate))
        if existing is None:
            return candidate
    raise AppError("SETUP_INCOMPLETE", "Could not generate a unique elevator code — try again.")


class BuildingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit = AuditService(session)

    async def create_building(
        self,
        *,
        name: str,
        address: str,
        co_op_name: str | None,
        latitude: float,
        longitude: float,
        notes: str,
        actor_id: UUID,
    ) -> Building:
        building = Building(
            name=name.strip(),
            address=address.strip(),
            co_op_name=co_op_name.strip() if co_op_name else None,
            latitude=latitude,
            longitude=longitude,
            notes=notes.strip(),
        )
        self.session.add(building)
        await self.session.flush()
        await self.audit.record("building.create", "building", str(building.id), actor_id, {"name": building.name})
        return building

    async def update_building(
        self,
        building: Building,
        *,
        name: str | None,
        address: str | None,
        co_op_name: str | None,
        latitude: float | None,
        longitude: float | None,
        notes: str | None,
        is_active: bool | None,
        actor_id: UUID,
    ) -> Building:
        if name:
            building.name = name.strip()
        if address:
            building.address = address.strip()
        if co_op_name is not None:
            building.co_op_name = co_op_name.strip() or None
        if latitude is not None:
            building.latitude = latitude
        if longitude is not None:
            building.longitude = longitude
        if notes is not None:
            building.notes = notes.strip()
        if is_active is not None:
            building.is_active = is_active
        await self.audit.record("building.update", "building", str(building.id), actor_id)
        return building

    async def building_with_elevators(self, building_id: UUID) -> Building:
        result = await self.session.execute(
            select(Building)
            .options(
                selectinload(Building.elevators),
                selectinload(Building.technicians).selectinload(BuildingTechnician.technician).selectinload(Technician.user),
            )
            .where(Building.id == building_id)
        )
        building = result.scalar_one_or_none()
        if building is None:
            raise AppError("NOT_FOUND", "Building not found.", status.HTTP_404_NOT_FOUND)
        return building

    async def add_elevator(
        self, building: Building, *, label: str, floor_range: str | None, actor_id: UUID
    ) -> Elevator:
        code = await generate_elevator_code(self.session)
        elevator = Elevator(
            building_id=building.id,
            label=label.strip(),
            floor_range=floor_range.strip() if floor_range else None,
            code=code,
        )
        self.session.add(elevator)
        await self.session.flush()
        await self.audit.record(
            "elevator.create", "elevator", str(elevator.id), actor_id,
            {"building_id": str(building.id), "label": elevator.label, "code": code},
        )
        await self._auto_assign_nearest_technician(building, actor_id)
        return elevator

    async def _auto_assign_nearest_technician(self, building: Building, actor_id: UUID) -> None:
        """Adding an elevator is often the first real sign a building needs
        coverage — if nobody's dedicated to it yet, pick the nearest
        eligible technician automatically instead of leaving it to an admin
        to notice and assign by hand. Never touches a building that already
        has a dedicated technician (manual assignments always win)."""
        already_assigned = await self.session.scalar(
            select(BuildingTechnician.id)
            .where(BuildingTechnician.building_id == building.id)
            .limit(1)
        )
        if already_assigned is not None:
            return
        result = await self.session.execute(
            select(Technician).where(
                Technician.is_active.is_(True),
                Technician.is_available.is_(True),
                Technician.is_on_leave.is_(False),
                Technician.latitude.is_not(None),
                Technician.longitude.is_not(None),
            )
        )
        candidates = list(result.scalars())
        if not candidates:
            return
        nearest = min(
            candidates,
            key=lambda t: haversine_meters(
                building.latitude, building.longitude, t.latitude, t.longitude
            ),
        )
        await self.assign_technician(building, nearest, actor_id)

    async def update_elevator(
        self,
        elevator: Elevator,
        *,
        label: str | None,
        floor_range: str | None,
        is_active: bool | None,
        actor_id: UUID,
    ) -> Elevator:
        if label:
            elevator.label = label.strip()
        if floor_range is not None:
            elevator.floor_range = floor_range.strip() or None
        if is_active is not None:
            elevator.is_active = is_active
        await self.audit.record("elevator.update", "elevator", str(elevator.id), actor_id)
        return elevator

    async def assign_technician(self, building: Building, technician: Technician, actor_id: UUID) -> BuildingTechnician:
        existing = await self.session.scalar(
            select(BuildingTechnician).where(
                BuildingTechnician.building_id == building.id, BuildingTechnician.technician_id == technician.id
            )
        )
        if existing is not None:
            return existing
        link = BuildingTechnician(building_id=building.id, technician_id=technician.id)
        self.session.add(link)
        await self.session.flush()
        await self.audit.record(
            "building.assign_technician", "building", str(building.id), actor_id, {"technician_id": str(technician.id)}
        )
        return link

    async def unassign_technician(self, building: Building, technician_id: UUID, actor_id: UUID) -> None:
        link = await self.session.scalar(
            select(BuildingTechnician).where(
                BuildingTechnician.building_id == building.id, BuildingTechnician.technician_id == technician_id
            )
        )
        if link is None:
            raise AppError("NOT_FOUND", "This technician isn't assigned to this building.", status.HTTP_404_NOT_FOUND)
        await self.session.delete(link)
        await self.audit.record(
            "building.unassign_technician", "building", str(building.id), actor_id, {"technician_id": str(technician_id)}
        )
