
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base


class Repository[T: Base]:
    def __init__(self, session: AsyncSession, model: type[T]) -> None:
        self.session = session
        self.model = model

    async def get(self, ident) -> T | None:
        return await self.session.get(self.model, ident)

    async def list(self) -> list[T]:
        result = await self.session.scalars(select(self.model))
        return list(result)
