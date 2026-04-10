from fastapi import APIRouter, Depends, status
from typing import Annotated, List
from app.core.dependencies import TheaterAccessChecker
from app.core.dependency_factory import get_screen_service
from app.models.db_model import User
from app.schema.manage import ScreenCreate, ScreenOut, ScreenUpdate
from app.services.auth.auth import get_current_user
from app.services.manage.screen import ScreenService

router = APIRouter(tags=["Screens"])

@router.post("/", response_model=ScreenOut, status_code=status.HTTP_201_CREATED)
async def add_screen(
    screen: ScreenCreate,
    screen_service: Annotated[ScreenService, Depends(get_screen_service)],
    current_user: Annotated[User, Depends(TheaterAccessChecker(ScreenCreate))]
):

    return await screen_service.create_screen(screen,current_user)

@router.get("/{screen_id}", response_model=ScreenOut)
async def read_screen(
    screen_id: int,
    screen_service: Annotated[ScreenService, Depends(get_screen_service)]
):
    return await screen_service.get_screen_by_id(screen_id)

@router.get("/theater/{theater_id}", response_model=List[ScreenOut])
async def list_theater_screens(
    theater_id: int,
    screen_service: Annotated[ScreenService, Depends(get_screen_service)]
):
    return await screen_service.list_screens_by_theater(theater_id)

@router.patch("/{screen_id}", response_model=ScreenOut)
async def patch_screen(
    screen_id: int,
    screen_update: ScreenUpdate,
    screen_service: Annotated[ScreenService, Depends(get_screen_service)]
):
    return await screen_service.update_screen(screen_id, screen_update)
