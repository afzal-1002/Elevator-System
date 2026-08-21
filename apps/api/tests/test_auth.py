async def test_staff_login_succeeds(client):
    response = await client.post(
        "/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "ElevatorFix!dev"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "admin@elevatorfix.local"
    assert "ADMIN" in body["roles"]


async def test_staff_login_wrong_password_rejected(client):
    response = await client.post(
        "/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "wrong"}
    )
    assert response.status_code == 401


async def test_forgot_password_issues_dev_token(client):
    response = await client.post("/api/v1/auth/forgot-password", json={"email": "admin@elevatorfix.local"})
    assert response.status_code == 200
    assert response.json()["details"]["dev_token"]


async def test_reset_password_then_login_with_new_password(client):
    forgot = await client.post("/api/v1/auth/forgot-password", json={"email": "admin@elevatorfix.local"})
    token = forgot.json()["details"]["dev_token"]
    reset = await client.post("/api/v1/auth/reset-password", json={"token": token, "password": "NewPassword!123"})
    assert reset.status_code == 200
    login = await client.post(
        "/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "NewPassword!123"}
    )
    assert login.status_code == 200


async def test_users_me_requires_auth(client):
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


async def test_users_me_returns_profile_when_logged_in(client):
    await client.post("/api/v1/auth/login", json={"email": "admin@elevatorfix.local", "password": "ElevatorFix!dev"})
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 200
    assert response.json()["email"] == "admin@elevatorfix.local"
