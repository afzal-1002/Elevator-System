from __future__ import annotations

from uuid import UUID

from fastapi import status
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import (
    STATUS_ASSIGNED,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_ON_SITE,
    STATUS_QUEUED,
    STATUS_RESOLVED,
    STATUS_SUBMITTED,
)
from app.core.errors import AppError
from app.core.ids import utcnow
from app.models import Technician, Ticket, TicketEvent, TicketSequence
from app.services.audit import AuditService
from app.services.dispatch import DispatchService
from app.services.status_machine import TicketStatusService
from app.services.telegram_notify import notify_technician_assigned


class TicketService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.status_machine = TicketStatusService()
        self.dispatch = DispatchService()
        self.audit = AuditService(session)

    async def next_public_number(self) -> str:
        year = utcnow().year
        seq = await self.session.get(TicketSequence, year)
        if seq is None:
            seq = TicketSequence(year=year, last_value=0)
            self.session.add(seq)
            await self.session.flush()
        seq.last_value += 1
        await self.session.flush()
        return f"EL-{year}-{seq.last_value:06d}"

    async def create_ticket(
        self,
        *,
        building_id: UUID,
        elevator_id: UUID,
        report_type: str,
        issue_type: str | None,
        description: str,
        reporter_phone: str | None,
        latitude: float,
        longitude: float,
    ) -> Ticket:
        """Creates the ticket and dispatches it immediately, synchronously — no
        AI step, no background job, so the resident sees the outcome ("help is
        coming" or "waiting for a technician") the instant they submit."""
        ticket = Ticket(
            public_number=await self.next_public_number(),
            status=STATUS_SUBMITTED,
            report_type=report_type,
            issue_type=issue_type,
            description=description,
            building_id=building_id,
            elevator_id=elevator_id,
            reporter_phone=reporter_phone,
        )
        self.session.add(ticket)
        await self.session.flush()
        await self.add_event(ticket, "report_submitted", None, STATUS_SUBMITTED, None, {"report_type": report_type})

        technician = await self.dispatch.select_technician(
            self.session, latitude, longitude, report_type=report_type, building_id=building_id
        )
        if technician is None:
            await self.transition(ticket, STATUS_QUEUED, None, "queued_no_technician", {})
        else:
            await self.assign_technician(ticket, technician, None, "automatic")
        return ticket

    async def add_event(
        self,
        ticket: Ticket,
        event_type: str,
        old_status: str | None,
        new_status: str | None,
        actor_id: UUID | None,
        metadata: dict,
    ) -> None:
        self.session.add(
            TicketEvent(
                ticket_id=ticket.id,
                event_type=event_type,
                old_status=old_status,
                new_status=new_status,
                performed_by=actor_id,
                metadata_json=metadata,
                created_at=utcnow(),
            )
        )

    async def transition(
        self, ticket: Ticket, new_status: str, actor_id: UUID | None, event_type: str, metadata: dict | None = None
    ) -> None:
        self.status_machine.assert_can_transition(ticket.status, new_status)
        old = ticket.status
        ticket.status = new_status
        await self.add_event(ticket, event_type, old, new_status, actor_id, metadata or {})

    async def get_ticket(self, ticket_id: UUID) -> Ticket:
        result = await self.session.execute(
            select(Ticket)
            .options(selectinload(Ticket.images), selectinload(Ticket.events))
            .where(Ticket.id == ticket_id)
        )
        ticket = result.scalar_one_or_none()
        if ticket is None:
            raise AppError("NOT_FOUND", "Ticket not found.", status.HTTP_404_NOT_FOUND)
        return ticket

    async def _release_capacity(self, ticket: Ticket) -> None:
        if ticket.assigned_technician_id is None:
            return
        technician = await self.session.get(Technician, ticket.assigned_technician_id)
        if technician:
            technician.active_ticket_count = max(0, (technician.active_ticket_count or 0) - 1)

    async def assign_technician(
        self, ticket: Ticket, technician: Technician, actor_id: UUID | None, reason: str | None = None
    ) -> None:
        if ticket.assigned_technician_id and ticket.assigned_technician_id != technician.id:
            await self._release_capacity(ticket)
        ticket.assigned_technician_id = technician.id
        ticket.assigned_at = utcnow()
        technician.active_ticket_count = (technician.active_ticket_count or 0) + 1
        if ticket.status in {STATUS_SUBMITTED, STATUS_QUEUED}:
            await self.transition(
                ticket, STATUS_ASSIGNED, actor_id, "technician_assigned",
                {"technician_id": str(technician.id), "reason": reason},
            )
        else:
            await self.add_event(
                ticket, "technician_reassigned", ticket.status, ticket.status, actor_id,
                {"technician_id": str(technician.id), "reason": reason},
            )
        await notify_technician_assigned(self.session, ticket, technician)

    async def mark_on_site(self, ticket: Ticket, actor_id: UUID | None) -> None:
        await self.transition(ticket, STATUS_ON_SITE, actor_id, "technician_arrived", {})
        ticket.on_site_at = utcnow()

    async def resolve(self, ticket: Ticket, actor_id: UUID | None, note: str | None = None) -> None:
        await self.transition(ticket, STATUS_RESOLVED, actor_id, "issue_resolved", {"note": note} if note else {})
        if note:
            ticket.progress_note = note
        ticket.resolved_at = utcnow()
        await self._release_capacity(ticket)

    async def close(self, ticket: Ticket, actor_id: UUID) -> None:
        await self.transition(ticket, STATUS_CLOSED, actor_id, "ticket_closed", {})
        ticket.closed_at = utcnow()

    async def cancel(self, ticket: Ticket, actor_id: UUID, reason: str) -> None:
        await self.transition(ticket, STATUS_CANCELLED, actor_id, "ticket_cancelled", {"reason": reason})
        ticket.rejection_reason = reason
        await self._release_capacity(ticket)

    def apply_filters(self, stmt: Select, **filters) -> Select:
        if filters.get("status"):
            stmt = stmt.where(Ticket.status == filters["status"])
        if filters.get("report_type"):
            stmt = stmt.where(Ticket.report_type == filters["report_type"])
        if filters.get("building_id"):
            stmt = stmt.where(Ticket.building_id == filters["building_id"])
        if filters.get("technician_id"):
            stmt = stmt.where(Ticket.assigned_technician_id == filters["technician_id"])
        if filters.get("q"):
            term = f"%{filters['q']}%"
            stmt = stmt.where(or_(Ticket.public_number.ilike(term), Ticket.description.ilike(term)))
        return stmt
