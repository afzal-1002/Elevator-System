from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import utcnow
from app.models import AuditLog


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record(
        self,
        action: str,
        resource_type: str,
        resource_id: str | None,
        actor_id: UUID | None,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> None:
        self.session.add(
            AuditLog(
                actor_id=actor_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                metadata_json=metadata or {},
                ip_address=ip_address,
                created_at=utcnow(),
            )
        )
