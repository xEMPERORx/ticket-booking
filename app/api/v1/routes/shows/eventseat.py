from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.dependency_factory import get_event_seat_service
from app.services.auth.auth import get_current_user
from app.services.showing.event_seat import EventSeatService


router = APIRouter(tags=["eventseat"])


@router.get("/{event_show_id}/map")
async def read_seating_map(
    event_show_id: int,
    service: Annotated[EventSeatService, Depends(get_event_seat_service)],
):
    return await service.get_seating_map(event_show_id)


@router.get("/{event_show_id}/seat/{seat_no}")
async def read_seat_status(
    event_show_id: int,
    seat_no: str,
    service: Annotated[EventSeatService, Depends(get_event_seat_service)],
):
    return await service.get_seat_details(event_show_id, seat_no)


@router.post("/lock/{event_show_id}/{seat_number}")
async def lock_seat_endpoint(
    event_show_id: int,
    seat_number: str,
    service: Annotated[EventSeatService, Depends(get_event_seat_service)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    return await service.lock_seat(
        event_show_id=event_show_id,
        seat_number=seat_number,
        user_id=str(current_user.id),
    )
