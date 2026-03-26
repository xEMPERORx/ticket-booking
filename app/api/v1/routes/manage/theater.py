from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List

from app.core.dependencies import permission_required
from app.database.db import get_db
from app.schema.manage import TheaterCreate, TheaterOut, TheaterUpdate
from app.services.manage.theater import TheaterService

router = APIRouter(tags=["Theaters"])

@router.post("/", response_model=TheaterOut, status_code=status.HTTP_201_CREATED)
async def add_theater(
    theater: TheaterCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await TheaterService(db).create_theater(theater)

@router.get("/{theater_id}", response_model=TheaterOut)
async def read_theater(
    theater_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await TheaterService(db).get_theater_by_id(theater_id)

@router.get("/", response_model=List[TheaterOut])
async def list_theaters(
    db: Annotated[AsyncSession, Depends(get_db)],
    city: str = Query(None, description="Filter theaters by city"),
    skip: int = 0,
    limit: int = 20
):
    if city:
        return await TheaterService(db).get_theaters_by_city(city)
    return await TheaterService(db).list_all_theaters(skip=skip, limit=limit)


@router.patch("/{theater_id}", response_model=TheaterOut)
async def patch_theater(
    theater_id: int,
    theater_update: TheaterUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):

   return await TheaterService(db).update_theater(theater_id, theater_update)
