from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import STATUS_TRACKING_LABEL
from app.core.errors import AppError
from app.database.session import get_db
from app.models import Technician, Ticket, User
from app.schemas.bot import (
    BotLinkTechnicianOut,
    BotLinkTechnicianRequest,
    BotTicketActionOut,
    BotTicketActionRequest,
)
from app.security.deps import require_bot_secret
from app.services.staff import normalize_telegram_username
from app.services.ticket import TicketService

router = APIRouter(prefix="/bot", tags=["bot"], dependencies=[Depends(require_bot_secret)])


def _action_out(ticket: Ticket) -> BotTicketActionOut:
    return BotTicketActionOut(
        ticket_id=ticket.id,
        public_number=ticket.public_number,
        status=ticket.status,
        status_label=STATUS_TRACKING_LABEL.get(ticket.status, ticket.status),
    )


async def _technician_for_chat(session: AsyncSession, chat_id: int) -> Technician:
    technician = await session.scalar(
        select(Technician).where(Technician.telegram_chat_id == chat_id)
    )
    if technician is None:
        raise AppError(
            "UNAUTHORIZED", "This chat isn't linked to a technician.", status.HTTP_401_UNAUTHORIZED
        )
    return technician


async def _ticket_owned_by(
    session: AsyncSession, ticket_id: UUID, technician: Technician
) -> Ticket:
    ticket = await TicketService(session).get_ticket(ticket_id)
    if ticket.assigned_technician_id != technician.id:
        raise AppError("FORBIDDEN", "This ticket isn't assigned to you.", status.HTTP_403_FORBIDDEN)
    return ticket


@router.post("/link", response_model=BotLinkTechnicianOut)
async def link_technician(
    payload: BotLinkTechnicianRequest, session: AsyncSession = Depends(get_db)
):
    """Called the first time a technician messages the bot with no elevator
    code — matches their Telegram @username (set by an admin from the
    backoffice) and records the chat_id notifications get pushed to."""
    username = normalize_telegram_username(payload.telegram_username)
    technician = (
        await session.scalar(select(Technician).where(Technician.telegram_username == username))
        if username
        else None
    )
    if technician is None:
        raise AppError(
            "NOT_FOUND",
            "No technician is registered with that Telegram username.",
            status.HTTP_404_NOT_FOUND,
        )
    technician.telegram_chat_id = payload.chat_id
    user = await session.get(User, technician.user_id)
    return BotLinkTechnicianOut(
        technician_id=technician.id, full_name=user.full_name if user else None
    )


@router.post("/tickets/{ticket_id}/on-site", response_model=BotTicketActionOut)
async def bot_mark_on_site(
    ticket_id: UUID, payload: BotTicketActionRequest, session: AsyncSession = Depends(get_db)
):
    technician = await _technician_for_chat(session, payload.chat_id)
    ticket = await _ticket_owned_by(session, ticket_id, technician)
    service = TicketService(session)
    await service.mark_on_site(ticket, technician.user_id)
    return _action_out(await service.get_ticket(ticket.id))


@router.post("/tickets/{ticket_id}/resolve", response_model=BotTicketActionOut)
async def bot_resolve_ticket(
    ticket_id: UUID, payload: BotTicketActionRequest, session: AsyncSession = Depends(get_db)
):
    technician = await _technician_for_chat(session, payload.chat_id)
    ticket = await _ticket_owned_by(session, ticket_id, technician)
    service = TicketService(session)
    await service.resolve(ticket, technician.user_id, payload.note)
    return _action_out(await service.get_ticket(ticket.id))
