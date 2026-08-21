import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.models import Technician
from tests.test_tickets import _building_and_elevator, _login_admin

BOT_SECRET = "test-bot-secret"


@pytest.fixture(autouse=True)
def _bot_secret(monkeypatch):
    monkeypatch.setenv("BOT_INTERNAL_SECRET", BOT_SECRET)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _headers(secret: str | None = BOT_SECRET) -> dict:
    return {"x-bot-secret": secret} if secret else {}


async def _some_technician(session) -> Technician:
    # Eager-loads .user — a request-scoped session always would (a fresh
    # request never has this row cached yet), but our shared test session
    # reuses one identity map across setup and the HTTP calls that follow, so
    # a plain, un-eager-loaded fetch here would poison later lazy access to
    # .user inside admin.py's response builder.
    return await session.scalar(select(Technician).options(selectinload(Technician.user)).limit(1))


async def test_bot_endpoints_reject_missing_or_wrong_secret(client):
    body = {"telegram_username": "anyone", "chat_id": 1}
    no_header = await client.post("/api/v1/bot/link", json=body)
    assert no_header.status_code == 401

    wrong_header = await client.post("/api/v1/bot/link", json=body, headers=_headers("wrong"))
    assert wrong_header.status_code == 401


async def test_admin_can_set_and_clear_a_technicians_telegram_username(client, session):
    await _login_admin(client)
    technician = await _some_technician(session)

    set_resp = await client.patch(
        f"/api/v1/admin/technicians/{technician.id}",
        json={"telegram_username": "https://t.me/DagemTsehay"},
    )
    assert set_resp.status_code == 200
    assert set_resp.json()["telegram_username"] == "dagemtsehay"
    assert set_resp.json()["telegram_linked"] is False

    clear_resp = await client.patch(
        f"/api/v1/admin/technicians/{technician.id}", json={"telegram_username": ""}
    )
    assert clear_resp.status_code == 200
    assert clear_resp.json()["telegram_username"] is None


async def test_admin_cannot_reuse_a_telegram_username_already_taken(client, session):
    await _login_admin(client)
    technicians = (
        await session.scalars(select(Technician).options(selectinload(Technician.user)))
    ).all()
    assert len(technicians) >= 2
    first, second = technicians[0], technicians[1]

    taken = await client.patch(
        f"/api/v1/admin/technicians/{first.id}", json={"telegram_username": "sharedhandle"}
    )
    assert taken.status_code == 200

    conflict = await client.patch(
        f"/api/v1/admin/technicians/{second.id}", json={"telegram_username": "@SharedHandle"}
    )
    assert conflict.status_code == 409


async def test_bot_link_matches_by_normalized_username_and_records_chat_id(client, session):
    technician = await _some_technician(session)
    technician.telegram_username = "dagemtsehay"
    await session.commit()

    response = await client.post(
        "/api/v1/bot/link",
        json={"telegram_username": "@DagemTsehay", "chat_id": 555},
        headers=_headers(),
    )
    assert response.status_code == 200
    assert response.json()["technician_id"] == str(technician.id)

    # Same shared session as the request, so this is the identical object the
    # endpoint mutated — no re-query needed (and session.refresh() wouldn't
    # see it anyway: it doesn't autoflush the object's own pending changes).
    assert technician.telegram_chat_id == 555


async def test_bot_link_rejects_an_unregistered_username(client):
    response = await client.post(
        "/api/v1/bot/link",
        json={"telegram_username": "nobody-registered", "chat_id": 1},
        headers=_headers(),
    )
    assert response.status_code == 404


async def test_changing_the_username_clears_a_previously_linked_chat(client, session):
    await _login_admin(client)
    technician = await _some_technician(session)
    technician.telegram_username = "old_handle"
    technician.telegram_chat_id = 999
    await session.commit()

    updated = await client.patch(
        f"/api/v1/admin/technicians/{technician.id}", json={"telegram_username": "new_handle"}
    )
    assert updated.status_code == 200
    assert updated.json()["telegram_linked"] is False
    assert technician.telegram_chat_id is None


async def test_bot_can_mark_on_site_and_resolve_own_ticket(client, session):
    building, elevator = await _building_and_elevator(session, "Ochota Residence")
    technician = await _some_technician(session)
    technician.telegram_username = "field_tech"
    technician.telegram_chat_id = 777
    await session.commit()

    created = await client.post(
        "/api/v1/tickets",
        data={
            "building_id": str(building.id),
            "elevator_id": str(elevator.id),
            "report_type": "EMERGENCY",
        },
    )
    ticket_id = created.json()["id"]

    await _login_admin(client)
    assigned = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign", json={"technician_id": str(technician.id)}
    )
    assert assigned.status_code == 200

    on_site = await client.post(
        f"/api/v1/bot/tickets/{ticket_id}/on-site", json={"chat_id": 777}, headers=_headers()
    )
    assert on_site.status_code == 200
    assert on_site.json()["status"] == "ON_SITE"

    resolved = await client.post(
        f"/api/v1/bot/tickets/{ticket_id}/resolve",
        json={"chat_id": 777, "note": "Fixed via Telegram"},
        headers=_headers(),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"


async def test_bot_cannot_act_on_a_ticket_assigned_to_someone_else(client, session):
    building, elevator = await _building_and_elevator(session, "Bielany Heights")
    technicians = (await session.scalars(select(Technician))).all()
    owner, outsider = technicians[0], technicians[1]
    owner.telegram_chat_id = None
    outsider.telegram_username = "outsider"
    outsider.telegram_chat_id = 1234
    await session.commit()

    created = await client.post(
        "/api/v1/tickets",
        data={
            "building_id": str(building.id),
            "elevator_id": str(elevator.id),
            "report_type": "EMERGENCY",
        },
    )
    ticket_id = created.json()["id"]

    await _login_admin(client)
    await client.post(f"/api/v1/tickets/{ticket_id}/assign", json={"technician_id": str(owner.id)})

    forbidden = await client.post(
        f"/api/v1/bot/tickets/{ticket_id}/on-site", json={"chat_id": 1234}, headers=_headers()
    )
    assert forbidden.status_code == 403


async def test_bot_action_from_an_unlinked_chat_is_unauthorized(client):
    response = await client.post(
        "/api/v1/bot/tickets/00000000-0000-0000-0000-000000000000/on-site",
        json={"chat_id": 424242},
        headers=_headers(),
    )
    assert response.status_code == 401
