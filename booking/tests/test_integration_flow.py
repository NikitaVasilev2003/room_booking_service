import pytest


@pytest.mark.asyncio
async def test_room_schedule_booking_flow(
    client,
    admin_token: str,
    user_token: str,
) -> None:
    from tests.conftest import future_weekday_date

    h_admin = {"Authorization": f"Bearer {admin_token}"}
    h_user = {"Authorization": f"Bearer {user_token}"}

    r = await client.get("/_info")
    assert r.status_code == 200

    r = await client.post("/rooms/create", json={"name": "IntRoom"}, headers=h_admin)
    assert r.status_code == 201
    room_id = r.json()["room"]["id"]

    r = await client.post(
        f"/rooms/{room_id}/schedule/create",
        json={"daysOfWeek": [1], "startTime": "09:00", "endTime": "12:00"},
        headers=h_admin,
    )
    assert r.status_code == 201, r.text

    day = future_weekday_date(1)
    r = await client.get(
        f"/rooms/{room_id}/slots/list",
        params={"date": day},
        headers=h_user,
    )
    assert r.status_code == 200, r.text
    slots = r.json()["slots"]
    assert len(slots) >= 1
    slot_id = slots[0]["id"]

    r = await client.post(
        "/bookings/create",
        json={"slotId": slot_id, "createConferenceLink": False},
        headers=h_user,
    )
    assert r.status_code == 201, r.text
    assert r.json()["booking"]["status"] == "active"


@pytest.mark.asyncio
async def test_cancel_booking_idempotent(client, admin_token: str, user_token: str) -> None:
    from tests.conftest import future_weekday_date

    h_admin = {"Authorization": f"Bearer {admin_token}"}
    h_user = {"Authorization": f"Bearer {user_token}"}

    r = await client.post("/rooms/create", json={"name": "CancelRoom"}, headers=h_admin)
    room_id = r.json()["room"]["id"]
    await client.post(
        f"/rooms/{room_id}/schedule/create",
        json={"daysOfWeek": [2], "startTime": "10:00", "endTime": "11:00"},
        headers=h_admin,
    )
    day = future_weekday_date(2)
    r = await client.get(
        f"/rooms/{room_id}/slots/list",
        params={"date": day},
        headers=h_user,
    )
    slot_id = r.json()["slots"][0]["id"]
    r = await client.post(
        "/bookings/create",
        json={"slotId": slot_id},
        headers=h_user,
    )
    booking_id = r.json()["booking"]["id"]

    r = await client.post(f"/bookings/{booking_id}/cancel", headers=h_user)
    assert r.status_code == 200
    assert r.json()["booking"]["status"] == "cancelled"

    r = await client.post(f"/bookings/{booking_id}/cancel", headers=h_user)
    assert r.status_code == 200
    assert r.json()["booking"]["status"] == "cancelled"


@pytest.mark.asyncio
async def test_register_login(client) -> None:
    r = await client.post(
        "/register",
        json={
            "email": "reg_integration@example.com",
            "password": "p@ssw0rd!",
            "role": "user",
        },
    )
    assert r.status_code == 201
    r = await client.post(
        "/login",
        json={"email": "reg_integration@example.com", "password": "p@ssw0rd!"},
    )
    assert r.status_code == 200
    assert "token" in r.json()
