from __future__ import annotations

import httpx

from app.config import get_settings


class ApiError(Exception):
    """Raised for any non-2xx response — carries the API's own error message
    (see app/core/errors.py on the API side) so handlers can show it as-is."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=get_settings().api_internal_url, timeout=15.0)


def _bot_client() -> httpx.AsyncClient:
    """Same base URL, plus the shared secret the /api/v1/bot/* router
    requires — those endpoints act on a technician's behalf from an
    unauthenticated chat, so there's no staff cookie to send instead."""
    settings = get_settings()
    headers = {"x-bot-secret": settings.bot_internal_secret}
    return httpx.AsyncClient(base_url=settings.api_internal_url, timeout=15.0, headers=headers)


async def lookup_elevator(code: str) -> dict:
    """GET /api/v1/elevators/by-code/{code} — the same unauthenticated lookup
    the portal's QR/manual-code flow uses. Raises ApiError on a bad code."""
    async with _client() as client:
        response = await client.get(f"/api/v1/elevators/by-code/{code}")
    if response.status_code != 200:
        raise ApiError(response.status_code, _error_message(response))
    return response.json()


async def create_ticket(
    *,
    building_id: str,
    elevator_id: str,
    report_type: str,
    issue_type: str | None = None,
    description: str = "",
    reporter_phone: str | None = None,
    photo: tuple[str, bytes, str] | None = None,
) -> dict:
    """POST /api/v1/tickets — the exact same unauthenticated endpoint the
    portal's report form submits to, so a Telegram report goes through the
    same validation and dispatch as a web one. `photo` is (filename, bytes,
    content_type) if the reporter attached one, matching the endpoint's
    optional `images` file field."""
    data = {
        "building_id": building_id,
        "elevator_id": elevator_id,
        "report_type": report_type,
        "description": description,
    }
    if issue_type:
        data["issue_type"] = issue_type
    if reporter_phone:
        data["reporter_phone"] = reporter_phone
    async with _client() as client:
        if photo:
            response = await client.post("/api/v1/tickets", data=data, files={"images": photo})
        else:
            response = await client.post("/api/v1/tickets", data=data)
    if response.status_code >= 300:
        raise ApiError(response.status_code, _error_message(response))
    return response.json()


async def link_technician(telegram_username: str, chat_id: int) -> dict:
    """POST /api/v1/bot/link — matches the sender's Telegram @username
    against what an admin entered for them in the backoffice, and records
    chat_id as where their assignment notifications go. Raises ApiError
    (404) if no technician is registered under that username."""
    async with _bot_client() as client:
        response = await client.post(
            "/api/v1/bot/link", json={"telegram_username": telegram_username, "chat_id": chat_id}
        )
    if response.status_code != 200:
        raise ApiError(response.status_code, _error_message(response))
    return response.json()


async def mark_ticket_on_site(ticket_id: str, chat_id: int) -> dict:
    async with _bot_client() as client:
        response = await client.post(
            f"/api/v1/bot/tickets/{ticket_id}/on-site", json={"chat_id": chat_id}
        )
    if response.status_code != 200:
        raise ApiError(response.status_code, _error_message(response))
    return response.json()


async def resolve_ticket(ticket_id: str, chat_id: int, note: str | None = None) -> dict:
    async with _bot_client() as client:
        response = await client.post(
            f"/api/v1/bot/tickets/{ticket_id}/resolve", json={"chat_id": chat_id, "note": note}
        )
    if response.status_code != 200:
        raise ApiError(response.status_code, _error_message(response))
    return response.json()


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return "The server didn't respond as expected. Please try again."
    return (body.get("error") or {}).get("message") or "Something went wrong. Please try again."
