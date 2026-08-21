from __future__ import annotations

import httpx
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import ISSUE_TYPE_LABELS, REPORT_TYPE_EMERGENCY
from app.models import Building, Elevator, Technician, Ticket

logger = structlog.get_logger(__name__)


def _maps_link(latitude: float, longitude: float) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}"


async def notify_technician_assigned(
    session: AsyncSession, ticket: Ticket, technician: Technician
) -> None:
    """Best-effort push notification for a newly (re)assigned technician —
    everything they'd need to head out without opening the backoffice: what
    kind of report, where (with a Google Maps link straight from the
    building's coordinates), which elevator, what was reported, and a callback
    number if one was left. Includes an inline button to mark themselves
    on-site once they arrive.

    Silently does nothing if the technician hasn't linked Telegram yet
    (`telegram_chat_id` unset) or if `TELEGRAM_BOT_TOKEN` isn't configured —
    and never raises: a Telegram outage must never break ticket assignment."""
    settings = get_settings()
    if not technician.telegram_chat_id or not settings.telegram_bot_token:
        return

    building = await session.get(Building, ticket.building_id)
    elevator = await session.get(Elevator, ticket.elevator_id)
    if building is None or elevator is None:
        return

    is_emergency = ticket.report_type == REPORT_TYPE_EMERGENCY
    header = "🚨 EMERGENCY — someone is stuck" if is_emergency else "🔧 New ticket assigned to you"
    issue_label = ISSUE_TYPE_LABELS.get(ticket.issue_type or "", ticket.issue_type or "—")

    lines = [
        f"{header}",
        f"Report {ticket.public_number}",
        "",
        f"📍 {building.name}",
        building.address,
        f"🗺 {_maps_link(building.latitude, building.longitude)}",
        f"🛗 {elevator.label}",
    ]
    if not is_emergency:
        lines.append(f"❓ {issue_label}")
    lines.append(f"📝 {ticket.description.strip() or '—'}")
    lines.append(f"📞 {ticket.reporter_phone or 'No callback number given'}")
    text = "\n".join(lines)

    arrive_button = {"text": "✅ I've arrived", "callback_data": f"tech:onsite:{ticket.id}"}
    reply_markup = {"inline_keyboard": [[arrive_button]]}

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    payload = {"chat_id": technician.telegram_chat_id, "text": text, "reply_markup": reply_markup}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning(
            "telegram_notify_failed",
            ticket_id=str(ticket.id),
            technician_id=str(technician.id),
            error=str(exc),
        )
