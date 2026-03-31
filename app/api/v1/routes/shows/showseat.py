from fastapi import APIRouter, Depends
from typing import Annotated
from app.core.dependency_factory import get_show_seat_service
from app.services.showing.show_seat import ShowSeatService

router = APIRouter(tags=["showseat"])


@router.get("/{show_id}/map")
async def read_seating_map(
    show_id: int,
    service: Annotated[ShowSeatService, Depends(get_show_seat_service)]
):
    """Returns the full grid (e.g. {"A1": "available", "A2": "booked"})"""
    return await service.get_seating_map(show_id)

@router.get("/{show_id}/seat/{seat_no}")
async def read_seat_status(
    show_id: int,
    seat_no: str,
    service: Annotated[ShowSeatService, Depends(get_show_seat_service)]
):
    """Check if a specific seat is available/locked/booked"""
    return await service.get_seat_details(show_id, seat_no)
