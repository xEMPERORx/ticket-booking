from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.dependency_factory import get_event_booking_service
from app.models.db_model import User
from app.schema.event import EventSeatBookingCreate, EventSectionBookingCreate, EventBookingOut
from app.services.auth.auth import get_current_user
from app.services.showing.event_booking import EventBookingService


router = APIRouter(tags=["event-booking"])


@router.post("/section/confirm", response_model=EventBookingOut, status_code=status.HTTP_201_CREATED)
async def confirm_section_booking(
    booking_data: EventSectionBookingCreate,
    service: Annotated[EventBookingService, Depends(get_event_booking_service)],
    user: Annotated[User, Depends(get_current_user)],
):
    return await service.finalize_section_booking(user_id=user.id, booking_data=booking_data)


@router.post("/seats/confirm", response_model=EventBookingOut, status_code=status.HTTP_201_CREATED)
async def confirm_seated_booking(
    booking_data: EventSeatBookingCreate,
    service: Annotated[EventBookingService, Depends(get_event_booking_service)],
    user: Annotated[User, Depends(get_current_user)],
):
    return await service.finalize_seated_booking(user_id=user.id, booking_data=booking_data)
