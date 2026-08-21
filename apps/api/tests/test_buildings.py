from sqlalchemy import select

from app.models import Building


async def _login_admin(client):
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "ElevatorFix!dev"}
    )
    assert resp.status_code == 200


async def test_public_can_list_active_buildings_without_auth(client):
    response = await client.get("/api/v1/buildings")
    assert response.status_code == 200
    names = [b["name"] for b in response.json()]
    assert "Marszałkowska Towers" in names


async def test_public_can_list_elevators_for_a_building(client, session):
    building = await session.scalar(select(Building).where(Building.name == "Marszałkowska Towers"))
    response = await client.get(f"/api/v1/buildings/{building.id}/elevators")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_admin_can_create_building_and_add_an_elevator(client):
    await _login_admin(client)
    created = await client.post(
        "/api/v1/admin/buildings",
        json={"name": "Test Tower", "address": "Test St 1", "latitude": 52.0, "longitude": 21.0, "notes": ""},
    )
    assert created.status_code == 201
    building_id = created.json()["id"]

    elevator = await client.post(
        f"/api/v1/admin/buildings/{building_id}/elevators",
        json={"label": "Elevator A", "floor_range": "G-10"},
    )
    assert elevator.status_code == 201
    assert elevator.json()["label"] == "Elevator A"

    detail = await client.get(f"/api/v1/admin/buildings/{building_id}")
    assert detail.status_code == 200
    assert len(detail.json()["elevators"]) == 1


async def test_anonymous_cannot_create_building(client):
    response = await client.post(
        "/api/v1/admin/buildings",
        json={"name": "Nope", "address": "Nowhere", "latitude": 0, "longitude": 0, "notes": ""},
    )
    assert response.status_code == 401


async def test_technician_cannot_create_building(client):
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "marek.tech@elevatorfix.local", "password": "ElevatorFix!dev"}
    )
    assert resp.status_code == 200
    response = await client.post(
        "/api/v1/admin/buildings",
        json={"name": "Nope", "address": "Nowhere", "latitude": 0, "longitude": 0, "notes": ""},
    )
    assert response.status_code == 403
