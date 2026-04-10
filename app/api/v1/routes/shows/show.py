from fastapi import APIRouter, Depends, status
from typing import Annotated, List
from app.core.dependencies import TheaterAccessChecker
from app.core.dependency_factory import get_show_service
from app.models.db_model import User
from app.schema.showing import ShowCreate, ShowOut, ShowUpdate
from app.services.auth.auth import get_current_user
from app.services.showing.show import ShowService

router = APIRouter(tags=["show"])

@router.post("/", response_model=ShowOut, status_code=status.HTTP_201_CREATED)
async def schedule_show(
    show: ShowCreate,
    show_service: Annotated[ShowService, Depends(get_show_service)],
    current_user: Annotated[User, Depends(TheaterAccessChecker(ShowCreate))]
):
    return await show_service.create_show(show,current_user)

@router.get("/{show_id}", response_model=ShowOut)
async def read_show(
    show_id: int,
    show_service: Annotated[ShowService, Depends(get_show_service)]
):
    return await show_service.get_show_by_id(show_id)

@router.get("/theater/{theater_id}", response_model=List[ShowOut])
async def list_theater_schedule(
    theater_id: int,
    show_service: Annotated[ShowService, Depends(get_show_service)]
):
    return await show_service.list_shows_by_theater(theater_id)

@router.patch("/{show_id}", response_model=ShowOut)
async def patch_show(
    show_id: int,
    show_update: ShowUpdate,
    show_service: Annotated[ShowService, Depends(get_show_service)]
):
    return await show_service.update_show(show_id, show_update)
