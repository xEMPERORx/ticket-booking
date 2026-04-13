from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from app.main import app
from app.database.redis_db import redis_connect


class _FakeJson:
    def __init__(self, parent):
        self.parent = parent

    async def get(self, key: str, path: str | None = None):
        if path in (None, "$"):
            return self.parent.data.get(key)

        obj = self.parent.data.get(key)
        if not obj:
            return None

        parts = path.replace("$.", "").split(".")
        current = obj
        for part in parts:
            if part not in current:
                return None
            current = current[part]

        if len(parts) == 1:
            return [current]
        return current

    async def set(self, key: str, path: str, value) -> bool:
        if not path:
            return False

        if path == "$":
            self.parent.data[key] = value
            return True

        obj = self.parent.data.setdefault(key, {})
        if not isinstance(obj, dict):
            return False

        parts = path.replace("$.", "").split(".")

        try:
            if len(parts) == 2:
                target = obj.setdefault(parts[0], {})
                if isinstance(target, dict):
                    target[parts[1]] = value
                    return True
                return False
            obj[parts[0]] = value
            return True
        except (TypeError, KeyError, IndexError):
            return False


class FakeRedis:
    def __init__(self):
        self.data = {}
        self.locks = {}
        self._json = _FakeJson(self)

    def json(self):
        return self._json

    async def exists(self, key: str):
        return 1 if key in self.locks else 0

    async def hget(self, key: str, field: str):
        payload = self.data.get(key, {})
        value = payload.get(field)
        if isinstance(value, dict):
            return value.get("status")
        return value

    async def set(self, key: str, value: str, ex: int | None = None, nx: bool = False):
        if nx and key in self.locks:
            return False
        self.locks[key] = value
        return True

    async def get(self, key: str):
        return self.locks.get(key)

    async def delete(self, key: str):
        self.locks.pop(key, None)
        return 1


@pytest.fixture(autouse=True)
def fake_redis_setup(monkeypatch):
    fake = FakeRedis()

    app.dependency_overrides[redis_connect] = lambda: fake

    monkeypatch.setattr("app.services.showing.show.redis_connect", lambda: fake)
    monkeypatch.setattr("app.services.showing.booking.send_booking_mail", lambda **kwargs: None)

    yield

    app.dependency_overrides.pop(redis_connect, None)


async def register_and_login(ac: AsyncClient, username: str, email: str, password: str):
    await ac.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
    )
    response = await ac.post(
        "/api/v1/auth/login",
        data={"username": username, "password": password},
    )
    return response.json()["access_token"]


async def setup_catalog(ac: AsyncClient):
    movie = await ac.post(
        "/api/v1/movies/",
        json={
            "title": "Arrival",
            "duration_mins": 116,
            "language": "English",
            "genre": "Sci-Fi",
            "rating": "PG-13",
        },
    )
    movie_id = movie.json()["id"]

    theater = await ac.post(
        "/api/v1/theaters/",
        json={"name": "Cine Hall", "city": "Surat", "address": "Ring Road"},
    )
    theater_id = theater.json()["id"]

    screen = await ac.post(
        "/api/v1/screens/",
        json={"theater_id": theater_id, "screen_no": 1, "capacity": 80},
    )
    screen_id = screen.json()["screen_no"]

    await ac.post(
        "/api/v1/seats/",
        json={
            "screen_id": screen_id,
            "seat_number": "A1",
            "row_label": "A",
            "column_no": 1,
            "seat_type": "SILVER",
        },
    )

    await ac.post(
        "/api/v1/seats/",
        json={
            "screen_id": screen_id,
            "seat_number": "A2",
            "row_label": "A",
            "column_no": 2,
            "seat_type": "SILVER",
        },
    )

    return movie_id, theater_id, screen_id


@pytest.mark.asyncio
async def test_show_create_get_and_list(ac: AsyncClient):
    movie_id, theater_id, screen_id = await setup_catalog(ac)

    start = datetime.now(timezone.utc).replace(microsecond=0)
    end = start + timedelta(hours=2)

    create_show = await ac.post(
        "/api/v1/shows/",
        json={
            "movie_id": movie_id,
            "theater_id": theater_id,
            "screen_id": screen_id,
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "base_price": "250.00",
        },
    )

    assert create_show.status_code == 201
    show_id = create_show.json()["id"]

    get_show = await ac.get(f"/api/v1/shows/{show_id}")
    assert get_show.status_code == 200

    list_shows = await ac.get(f"/api/v1/shows/theater/{theater_id}")
    assert list_shows.status_code == 200
    assert len(list_shows.json()) >= 1


@pytest.mark.asyncio
async def test_show_seat_map_and_booking_flow(ac: AsyncClient):
    token = await register_and_login(
        ac,
        username="booker",
        email="booker@example.com",
        password="password123",
    )

    movie_id, theater_id, screen_id = await setup_catalog(ac)

    start = datetime.now(timezone.utc).replace(microsecond=0)
    end = start + timedelta(hours=2)

    show_response = await ac.post(
        "/api/v1/shows/",
        json={
            "movie_id": movie_id,
            "theater_id": theater_id,
            "screen_id": screen_id,
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "base_price": "300.00",
        },
    )
    show_id = show_response.json()["id"]

    map_response = await ac.get(f"/api/v1/show-seats/{show_id}/map")
    assert map_response.status_code == 200
    assert "A1" in map_response.json()

    headers = {"Authorization": f"Bearer {token}"}

    lock_response = await ac.post(
        f"/api/v1/bookings/lock/{show_id}",
        params=[("seat_number", "A1"), ("seat_number", "A2")],
        headers=headers,
    )
    assert lock_response.status_code == 200

    confirm_response = await ac.post(
        "/api/v1/bookings/confirm",
        json={"show_id": show_id, "seat_numbers": ["A1", "A2"]},
        headers=headers,
    )
    assert confirm_response.status_code == 200
    assert confirm_response.json()["show_id"] == show_id
    assert confirm_response.json()["status"] == "confirmed"
    assert confirm_response.json()["seat_numbers"] == ["A1", "A2"]
