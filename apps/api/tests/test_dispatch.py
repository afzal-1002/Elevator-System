from sqlalchemy import select

from app.core.constants import REPORT_TYPE_EMERGENCY, REPORT_TYPE_NORMAL
from app.models import Technician, User
from app.services.dispatch import DispatchService


async def _technician_by_email(session, email: str) -> Technician:
    user = await session.scalar(select(User).where(User.email == email))
    return await session.scalar(select(Technician).where(Technician.user_id == user.id))


async def test_emergency_picks_nearest_technician(session):
    # marek.tech is seeded at the exact same coordinates as Marszałkowska Towers.
    service = DispatchService()
    picked = await service.select_technician(session, 52.2297, 21.0122, report_type=REPORT_TYPE_EMERGENCY)
    assert picked is not None
    user = await session.get(User, picked.user_id)
    assert user.email == "marek.tech@elevatorfix.local"


async def test_dispatch_skips_unavailable_technicians(session):
    marek = await _technician_by_email(session, "marek.tech@elevatorfix.local")
    marek.is_available = False
    await session.flush()

    service = DispatchService()
    picked = await service.select_technician(session, 52.2297, 21.0122, report_type=REPORT_TYPE_EMERGENCY)
    assert picked is not None
    assert picked.id != marek.id


async def test_dispatch_skips_technicians_on_leave(session):
    marek = await _technician_by_email(session, "marek.tech@elevatorfix.local")
    marek.is_on_leave = True
    await session.flush()

    service = DispatchService()
    picked = await service.select_technician(session, 52.2297, 21.0122, report_type=REPORT_TYPE_EMERGENCY)
    assert picked is not None
    assert picked.id != marek.id


async def test_dispatch_returns_none_when_nobody_is_eligible(session):
    result = await session.execute(select(Technician))
    for tech in result.scalars():
        tech.is_active = False
    await session.flush()

    service = DispatchService()
    picked = await service.select_technician(session, 52.2297, 21.0122, report_type=REPORT_TYPE_NORMAL)
    assert picked is None
