from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List
from app.database.db import get_db
from app.schema.manage import ScreenCreate, ScreenOut, ScreenUpdate
from app.services.manage.screen import ScreenService

router = APIRouter(tags=["Screens"])

@router.post("/", response_model=ScreenOut, status_code=status.HTTP_201_CREATED)
async def add_screen(
    screen: ScreenCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):

    return await ScreenService(db).create_screen(screen)

@router.get("/{screen_id}", response_model=ScreenOut)
async def read_screen(
    screen_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ScreenService(db).get_screen_by_id(screen_id)

@router.get("/theater/{theater_id}", response_model=List[ScreenOut])
async def list_theater_screens(
    theater_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ScreenService(db).list_screens_by_theater(theater_id)

@router.patch("/{screen_id}", response_model=ScreenOut)
async def patch_screen(
    screen_id: int,
    screen_update: ScreenUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ScreenService(db).update_screen(screen_id, screen_update)
