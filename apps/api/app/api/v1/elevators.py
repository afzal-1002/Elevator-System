from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.database.session import get_db
from app.models import Building, Elevator
from app.schemas.catalog import ElevatorLookupOut

router = APIRouter(prefix="/elevators", tags=["elevators"])


@router.get("/by-code/{code}", response_model=ElevatorLookupOut)
async def lookup_by_code(code: str, session: AsyncSession = Depends(get_db)):
    """Deliberately unauthenticated — this is what the QR code (or the 4-digit
    code printed under it, for anyone who can't scan) on the in-cabin poster
    resolves to. The report form needs this before the resident has done
    anything else, so there's nothing to gate it behind."""
    result = await session.execute(
        select(Elevator, Building)
        .join(Building, Building.id == Elevator.building_id)
        .where(Elevator.code == code.strip(), Elevator.is_active.is_(True), Building.is_active.is_(True))
    )
    row = result.first()
    if row is None:
        raise AppError("NOT_FOUND", "This code isn't recognized.", 404)
    elevator, building = row
    return ElevatorLookupOut(
        elevator_id=elevator.id,
        elevator_label=elevator.label,
        code=elevator.code,
        building_id=building.id,
        building_name=building.name,
        building_address=building.address,
    )
