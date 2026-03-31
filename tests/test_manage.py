import pytest
from httpx import AsyncClient


async def create_movie(ac: AsyncClient):
    response = await ac.post(
        "/api/v1/movies/",
        json={
            "title": "Inception",
            "duration_mins": 148,
            "language": "English",
            "genre": "Sci-Fi",
            "rating": "PG-13",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


async def create_theater(ac: AsyncClient):
    response = await ac.post(
        "/api/v1/theaters/",
        json={
            "name": "PVR",
            "city": "Ahmedabad",
            "address": "Main Road",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


async def create_screen(ac: AsyncClient, theater_id: int):
    response = await ac.post(
        "/api/v1/screens/",
        json={
            "theater_id": theater_id,
            "screen_no": 1,
            "capacity": 120,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_movie_create_get_and_list(ac: AsyncClient):
    """Scenario: get movie and movie list"""
    movie_id = await create_movie(ac)

    get_response = await ac.get(f"/api/v1/movies/{movie_id}")
    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Inception"

    list_response = await ac.get("/api/v1/movies/?skip=0&limit=10")
    assert list_response.status_code == 200
    assert isinstance(list_response.json(), list)


@pytest.mark.asyncio
async def test_theater_create_filter_and_patch(ac: AsyncClient):
    """Scenario: get Theater and theater list"""
    theater_id = await create_theater(ac)

    by_city = await ac.get("/api/v1/theaters/?city=Ahmedabad")
    assert by_city.status_code == 200
    assert len(by_city.json()) >= 1

    patch_response = await ac.patch(
        f"/api/v1/theaters/{theater_id}",
        json={"name": "PVR Central"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["name"] == "PVR Central"


@pytest.mark.asyncio
async def test_screen_create_list_and_patch(ac: AsyncClient):
    """Scenario: get screen of a theater and patch """
    theater_id = await create_theater(ac)
    screen = await create_screen(ac, theater_id)

    list_response = await ac.get(f"/api/v1/screens/theater/{theater_id}")
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 1

    patch_response = await ac.patch(
        f"/api/v1/screens/{screen['screen_no']}",
        json={"capacity": 150},
    )

    assert patch_response.status_code == 200
    assert patch_response.json()["capacity"] == 150


@pytest.mark.asyncio
async def test_seat_create_bulk_get_and_patch(ac: AsyncClient):
    """Scenario: Create seat and test bulk create and patch"""
    theater_id = await create_theater(ac)
    screen = await create_screen(ac, theater_id)

    create_response = await ac.post(
        "/api/v1/seats/",
        json={
            "screen_id": screen["screen_no"],
            "seat_number": "A1",
            "row_label": "A",
            "column_no": 1,
            "seat_type": "SILVER",
        },
    )
    assert create_response.status_code == 201
    seat_id = create_response.json()["id"]

    bulk_response = await ac.post(
        "/api/v1/seats/bulk",
        json=[
            {
                "screen_id": screen["screen_no"],
                "seat_number": "A2",
                "row_label": "A",
                "column_no": 2,
                "seat_type": "SILVER",
            },
            {
                "screen_id": screen["screen_no"],
                "seat_number": "A3",
                "row_label": "A",
                "column_no": 3,
                "seat_type": "GOLD",
            },
        ],
    )
    assert bulk_response.status_code == 201

    list_response = await ac.get(f"/api/v1/seats/screen/{screen['screen_no']}")
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 3

    patch_response = await ac.patch(
        f"/api/v1/seats/{seat_id}",
        json={"seat_type": "PLATINUM"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["seat_type"] == "PLATINUM"
