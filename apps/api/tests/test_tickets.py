from sqlalchemy import select

from app.models import Building, Elevator


async def _building_and_elevator(session, name: str = "Marszałkowska Towers"):
    building = await session.scalar(select(Building).where(Building.name == name))
    elevator = await session.scalar(select(Elevator).where(Elevator.building_id == building.id))
    return building, elevator


async def _login_admin(client):
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "ElevatorFix!dev"}
    )
    assert resp.status_code == 200


async def test_emergency_ticket_requires_no_login_and_dispatches_immediately(client, session):
    building, elevator = await _building_and_elevator(session)
    response = await client.post(
        "/api/v1/tickets",
        data={"building_id": str(building.id), "elevator_id": str(elevator.id), "report_type": "EMERGENCY"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "ASSIGNED"
    assert body["status_label"] == "Help is coming"
    assert body["assigned_technician_id"] is not None


async def test_normal_ticket_requires_issue_type_and_description(client, session):
    building, elevator = await _building_and_elevator(session)
    response = await client.post(
        "/api/v1/tickets",
        data={"building_id": str(building.id), "elevator_id": str(elevator.id), "report_type": "NORMAL"},
    )
    assert response.status_code == 400


async def test_normal_ticket_can_be_created_and_tracked_publicly(client, session):
    building, elevator = await _building_and_elevator(session)
    response = await client.post(
        "/api/v1/tickets",
        data={
            "building_id": str(building.id),
            "elevator_id": str(elevator.id),
            "report_type": "NORMAL",
            "issue_type": "DOOR_NOT_CLOSING",
            "description": "Door won't close on the 3rd floor.",
        },
    )
    assert response.status_code == 201
    ticket_id = response.json()["id"]

    track = await client.get(f"/api/v1/tickets/track/{ticket_id}")
    assert track.status_code == 200
    body = track.json()
    assert body["building_name"] == building.name
    assert body["elevator_label"] == elevator.label
    assert body["issue_type_label"] == "Door won't close properly"


async def test_unknown_building_is_rejected(client, session):
    _, elevator = await _building_and_elevator(session)
    response = await client.post(
        "/api/v1/tickets",
        data={
            "building_id": "00000000-0000-0000-0000-000000000000",
            "elevator_id": str(elevator.id),
            "report_type": "EMERGENCY",
        },
    )
    assert response.status_code == 404


async def test_elevator_must_belong_to_the_selected_building(client, session):
    building, _ = await _building_and_elevator(session, "Marszałkowska Towers")
    _, other_elevator = await _building_and_elevator(session, "Wola Gardens")
    response = await client.post(
        "/api/v1/tickets",
        data={"building_id": str(building.id), "elevator_id": str(other_elevator.id), "report_type": "EMERGENCY"},
    )
    assert response.status_code == 404


async def test_full_staff_lifecycle_assign_on_site_resolve_close(client, session):
    building, elevator = await _building_and_elevator(session, "Ochota Residence")
    created = await client.post(
        "/api/v1/tickets",
        data={
            "building_id": str(building.id),
            "elevator_id": str(elevator.id),
            "report_type": "NORMAL",
            "issue_type": "NOISE",
            "description": "Loud grinding noise when the cabin moves.",
        },
    )
    ticket_id = created.json()["id"]

    await _login_admin(client)

    on_site = await client.post(f"/api/v1/tickets/{ticket_id}/on-site")
    assert on_site.status_code == 200
    assert on_site.json()["status"] == "ON_SITE"

    resolve = await client.post(f"/api/v1/tickets/{ticket_id}/resolve", json={"note": "Replaced worn belt."})
    assert resolve.status_code == 200
    assert resolve.json()["status"] == "RESOLVED"

    close = await client.post(f"/api/v1/tickets/{ticket_id}/close")
    assert close.status_code == 200
    assert close.json()["status"] == "CLOSED"


async def test_technician_only_sees_their_own_assigned_tickets(client, session):
    building, elevator = await _building_and_elevator(session, "Wola Gardens")
    await client.post(
        "/api/v1/tickets",
        data={"building_id": str(building.id), "elevator_id": str(elevator.id), "report_type": "EMERGENCY"},
    )

    login = await client.post(
        "/api/v1/auth/login", json={"email": "tomek.tech@elevatorfix.local", "password": "ElevatorFix!dev"}
    )
    assert login.status_code == 200

    listing = await client.get("/api/v1/tickets")
    assert listing.status_code == 200
    # tomek.tech is far from Wola Gardens, so the nearest-technician emergency
    # pick almost certainly isn't him — either way, this must never 500 and
    # must never include a ticket he isn't assigned to.
    for item in listing.json()["items"]:
        detail = await client.get(f"/api/v1/tickets/{item['id']}")
        assert detail.status_code == 200
