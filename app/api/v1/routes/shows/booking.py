from fastapi import APIRouter, Depends,status
from app.database.redis_db import redis_connect
from typing import Annotated
from app.models.db_model import User
from app.schema.showing import BookingCreate, BookingOut
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis
from app.database.db import get_db
from app.services.showing.booking import BookingService
from app.services.auth.auth import get_current_user
from app.services.showing.seat_lock import SeatLockService

router = APIRouter(tags=["book"])


@router.post("/lock/{show_id}/{seat_no}/{seat_number}", status_code=status.HTTP_200_OK)
async def lock_seat_endpoint(
    show_id: int,
    show_seat_id:int,
    seat_number:str,
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
    current_user: Annotated[dict, Depends(get_current_user)]
):
    """Triggers the 10-minute Redis lock for a specific seat"""
    service = SeatLockService(redis_client)


    return await service.lock_seat(
        show_id=show_id,
        show_seat_id=show_seat_id,
        seat_number=seat_number,
        user_id= str(current_user.id)
    )


@router.post("/confirm", response_model=BookingOut)
async def confirm_booking(
    booking_data: BookingCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)],
    user: Annotated[User,Depends(get_current_user)]
):
    service = BookingService(db, redis_client)
    return await service.finalize_booking(
        user_id=user.id,
        show_id=booking_data.show_id,
        show_seat_id=booking_data.show_seat_id,
        seat_number=booking_data.seat_number
    )
