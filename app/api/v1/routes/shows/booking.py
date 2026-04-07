from fastapi import APIRouter, Depends, Header,status
from typing import Annotated
from app.models.db_model import User
from app.schema.showing import BookingCreate, BookingOut
from app.core.dependency_factory import get_booking_service, get_seat_lock_service
from app.services.showing.booking import BookingService
from app.services.auth.auth import get_current_user
from app.services.showing.seat_lock import SeatLockService

router = APIRouter(tags=["book"])


@router.post("/lock/{show_id}/{seat_number}", status_code=status.HTTP_200_OK)
async def lock_seat_endpoint(
    show_id: int,
    seat_number:str,
    service: Annotated[SeatLockService, Depends(get_seat_lock_service)],
    current_user: Annotated[dict, Depends(get_current_user)]
):
    """Triggers the 10-minute Redis lock for a specific seat"""
    return await service.lock_seat(
        show_id=show_id,
        seat_number=seat_number,
        user_id= str(current_user.id)
    )


@router.post("/confirm", response_model=BookingOut)
async def confirm_booking(
    booking_data: BookingCreate,
    service: Annotated[BookingService, Depends(get_booking_service)],
    user: Annotated[User,Depends(get_current_user)],
    x_idempotency_key: str = Header(...)
):
    return await service.finalize_booking(
        user_id=user.id,
        show_id=booking_data.show_id,
        seat_number=booking_data.seat_number,
        x_idempotency_key=x_idempotency_key
    )
