import uuid
from fastapi import APIRouter, Depends, status, Query
from typing import Annotated, List, Optional

from app.core.dependency_factory import get_theater_service
from app.schema.manage import TheaterCreate, TheaterOut, TheaterUpdate
from app.services.manage.theater import TheaterService

router = APIRouter(tags=["Theaters"])

@router.post("/", response_model=TheaterOut, status_code=status.HTTP_201_CREATED)
async def add_theater(
    theater: TheaterCreate,
    theater_service: Annotated[TheaterService, Depends(get_theater_service)]
):
    return await theater_service.create_theater(theater)

@router.get("/{theater_id}", response_model=TheaterOut)
async def read_theater(
    theater_id: int,
    theater_service: Annotated[TheaterService, Depends(get_theater_service)]
):
    return await theater_service.get_theater_by_id(theater_id)

@router.get("/", response_model=List[TheaterOut])
async def list_theaters(
    theater_service: Annotated[TheaterService, Depends(get_theater_service)],
    city: Annotated[Optional[str], Query(description="Filter theaters by city")] = None,
    skip: int = 0,
    limit: int = 20
):
    if city:
        return await theater_service.get_theaters_by_city(city)
    return await theater_service.list_all_theaters(skip=skip, limit=limit)


@router.patch("/{theater_id}", response_model=TheaterOut)
async def patch_theater(
    theater_id: int,
    theater_update: TheaterUpdate,
    theater_service: Annotated[TheaterService, Depends(get_theater_service)]
):

   return await theater_service.update_theater(theater_id, theater_update)


@router.post("/{user_id}/assign/{theater_id}")
async def add_venue_admin(
    user_id: uuid.UUID,
    theater_id: int,
    theater_service: Annotated[TheaterService,Depends(get_theater_service)]
):
    return await theater_service.venue_admin(user_id,theater_id)
