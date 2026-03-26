from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List
from app.database.db import get_db
from app.schema.showing import ShowCreate, ShowOut, ShowUpdate
from app.services.showing.show import ShowService

router = APIRouter(tags=["show"])

@router.post("/", response_model=ShowOut, status_code=status.HTTP_201_CREATED)
async def schedule_show(
    show: ShowCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ShowService(db).create_show(show)

@router.get("/{show_id}", response_model=ShowOut)
async def read_show(
    show_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ShowService(db).get_show_by_id(show_id)

@router.get("/theater/{theater_id}", response_model=List[ShowOut])
async def list_theater_schedule(
    theater_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ShowService(db).list_shows_by_theater(theater_id)

@router.patch("/{show_id}", response_model=ShowOut)
async def patch_show(
    show_id: int,
    show_update: ShowUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ShowService(db).update_show(show_id, show_update)
