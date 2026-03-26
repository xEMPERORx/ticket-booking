from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List

from app.core.dependencies import permission_required
from app.database.db import get_db
from app.schema.manage import SeatMasterCreate, SeatMasterOut, SeatMasterUpdate
from app.services.manage.seat_master import SeatService

router = APIRouter(tags=["Seats"])

@router.post("/", response_model=SeatMasterOut, status_code=status.HTTP_201_CREATED)
async def add_single_seat(
    seat: SeatMasterCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await SeatService(db).create_seat(seat)

@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def add_multiple_seats(
    seats: List[SeatMasterCreate],
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await SeatService(db).bulk_create_seats(seats)

@router.get("/screen/{screen_id}", response_model=List[SeatMasterOut])
async def get_screen_layout(
    screen_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await SeatService(db).get_seats_by_screen(screen_id)

@router.patch("/{seat_id}", response_model=SeatMasterOut)
async def patch_seat(
    seat_id: int,
    seat_update: SeatMasterUpdate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await SeatService(db).update_seat(seat_id, seat_update)
