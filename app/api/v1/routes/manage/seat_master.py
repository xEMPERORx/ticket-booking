from fastapi import APIRouter, Depends, status
from typing import Annotated, List

from app.core.dependency_factory import get_seat_service
from app.schema.manage import SeatMasterCreate, SeatMasterOut, SeatMasterUpdate
from app.services.manage.seat_master import SeatService

router = APIRouter(tags=["Seats"])

@router.post("/", response_model=SeatMasterOut, status_code=status.HTTP_201_CREATED)
async def add_single_seat(
    seat: SeatMasterCreate,
    seat_service: Annotated[SeatService, Depends(get_seat_service)]
):
    return await seat_service.create_seat(seat)

@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def add_multiple_seats(
    seats: List[SeatMasterCreate],
    seat_service: Annotated[SeatService, Depends(get_seat_service)]
):
    return await seat_service.bulk_create_seats(seats)

@router.get("/screen/{screen_id}", response_model=List[SeatMasterOut])
async def get_screen_layout(
    screen_id: int,
    seat_service: Annotated[SeatService, Depends(get_seat_service)]
):
    return await seat_service.get_seats_by_screen(screen_id)

@router.patch("/{seat_id}", response_model=SeatMasterOut)
async def patch_seat(
    seat_id: int,
    seat_update: SeatMasterUpdate,
    seat_service: Annotated[SeatService, Depends(get_seat_service)]
):
    return await seat_service.update_seat(seat_id, seat_update)
