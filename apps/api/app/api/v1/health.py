from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.common import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
async def health(session: AsyncSession = Depends(get_db)) -> HealthStatus:
    database = "unhealthy"
    try:
        await session.execute(text("SELECT 1"))
        database = "healthy"
    except Exception:
        database = "unhealthy"
    return HealthStatus(api="healthy", database=database)
