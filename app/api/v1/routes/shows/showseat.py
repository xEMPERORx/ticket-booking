from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, Dict
import redis.asyncio as redis
from app.database.db import get_db
from app.database.redis_db import redis_connect
from app.services.showing.show_seat import ShowSeatService

router = APIRouter(tags=["showseat"])


@router.get("/{show_id}/map")
async def read_seating_map(
    show_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)]
):
    """Returns the full grid (e.g. {"A1": "available", "A2": "booked"})"""
    service = ShowSeatService(db, redis_client)
    return await service.get_seating_map(show_id)

@router.get("/{show_id}/seat/{seat_no}")
async def read_seat_status(
    show_id: int,
    seat_no: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(redis_connect)]
):
    """Check if a specific seat is available/locked/booked"""
    service = ShowSeatService(db, redis_client)
    return await service.get_seat_details(show_id, seat_no)
