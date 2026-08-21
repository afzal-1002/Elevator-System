from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ACTIVE_TICKET_STATUSES, REPORT_TYPE_EMERGENCY
from app.core.geo import haversine_meters
from app.models import BuildingTechnician, Technician, Ticket


class DispatchService:
    """Finds who should be sent to a ticket.

    If the building has its own dedicated technician(s) (assigned from the
    building's page in the backoffice) and at least one of them is currently
    eligible, the pick always comes from that set — a resident's report goes
    straight to someone who actually knows the building. Otherwise (no
    dedicated technician, or none of them are free right now) it falls back
    to the general pool, so a ticket is never left stranded just because a
    building's own technician happens to be off today.

    Emergency reports rank purely on distance within whichever pool is in
    play — someone stuck in a cabin needs whoever can get there fastest, not
    whoever happens to be least busy. Normal reports rank on workload first
    (spread the work out) and use distance only as a tiebreaker.
    """

    async def select_technician(
        self,
        session: AsyncSession,
        latitude: float,
        longitude: float,
        *,
        report_type: str,
        building_id: UUID | None = None,
    ) -> Technician | None:
        pool = await self._eligible_building_technicians(session, building_id) if building_id else []
        if not pool:
            pool = await self._eligible_technicians(session)
        if not pool:
            return None

        workloads: dict = {}
        for tech in pool:
            count = await session.scalar(
                select(func.count()).select_from(Ticket).where(
                    Ticket.assigned_technician_id == tech.id,
                    Ticket.status.in_(ACTIVE_TICKET_STATUSES),
                )
            )
            workloads[tech.id] = int(count or 0)
            tech.active_ticket_count = workloads[tech.id]

        def distance_of(tech: Technician) -> float:
            if tech.latitude is None or tech.longitude is None:
                # Unknown location sorts last rather than winning ties at 0.0 —
                # an unlocated technician shouldn't look "closest" by default.
                return float("inf")
            return haversine_meters(latitude, longitude, tech.latitude, tech.longitude)

        if report_type == REPORT_TYPE_EMERGENCY:
            return min(pool, key=distance_of)
        return min(pool, key=lambda t: (workloads[t.id], distance_of(t)))

    @staticmethod
    async def _eligible_technicians(session: AsyncSession) -> list[Technician]:
        result = await session.execute(
            select(Technician).where(
                Technician.is_active.is_(True),
                Technician.is_available.is_(True),
                Technician.is_on_leave.is_(False),
            )
        )
        return list(result.scalars())

    @staticmethod
    async def _eligible_building_technicians(session: AsyncSession, building_id: UUID) -> list[Technician]:
        result = await session.execute(
            select(Technician)
            .join(BuildingTechnician, BuildingTechnician.technician_id == Technician.id)
            .where(
                BuildingTechnician.building_id == building_id,
                Technician.is_active.is_(True),
                Technician.is_available.is_(True),
                Technician.is_on_leave.is_(False),
            )
        )
        return list(result.scalars())
