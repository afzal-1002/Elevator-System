from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.database.session import get_db
from app.models import Building, Elevator
from app.schemas.catalog import BuildingOut, ElevatorOut

router = APIRouter(prefix="/buildings", tags=["buildings"])


@router.get("", response_model=list[BuildingOut])
async def list_buildings(session: AsyncSession = Depends(get_db)):
    # Deliberately unauthenticated — a resident needs to pick their building
    # before (and without) signing in to anything, because there's nothing to
    # sign in to.
    rows = (
        await session.scalars(select(Building).where(Building.is_active.is_(True)).order_by(Building.name))
    ).all()
    return [
        BuildingOut(
            id=b.id,
            name=b.name,
            address=b.address,
            co_op_name=b.co_op_name,
            latitude=b.latitude,
            longitude=b.longitude,
            notes=b.notes,
            is_active=b.is_active,
        )
        for b in rows
    ]


@router.get("/{building_id}/elevators", response_model=list[ElevatorOut])
async def list_elevators(building_id: UUID, session: AsyncSession = Depends(get_db)):
    building = await session.get(Building, building_id)
    if building is None or not building.is_active:
        raise AppError("NOT_FOUND", "This building could not be found.", 404)
    rows = (
        await session.scalars(
            select(Elevator)
            .where(Elevator.building_id == building_id, Elevator.is_active.is_(True))
            .order_by(Elevator.label)
        )
    ).all()
    return list(rows)
