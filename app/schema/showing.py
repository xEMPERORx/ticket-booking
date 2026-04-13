from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime
from typing import Optional
from decimal import Decimal
from uuid import UUID
from app.models.db_model import BookingStatus

class ShowBase(BaseModel):
    movie_id: int
    theater_id: int
    screen_id: int
    start_time: datetime
    end_time: datetime
    base_price: Decimal = Field(..., max_digits=10, decimal_places=2, gt=0)


class ShowCreate(ShowBase):
    @field_validator('end_time')
    @classmethod
    def check_time_order(cls, v: datetime, info):
        """Ensures the show doesn't end before it starts"""
        if 'start_time' in info.data and v <= info.data['start_time']:
            raise ValueError('end_time must be after start_time')
        return v


class ShowUpdate(BaseModel):
    movie_id: Optional[int] = None
    theater_id: Optional[int] = None
    screen_id: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    base_price: Optional[Decimal] = None

class ShowOut(ShowBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LockingData(BaseModel):
    show_id: int
    seat_numbers: list[str] = Field(..., min_length=1)

class BookingCreate(BaseModel):
    show_id: int
    seat_numbers: list[str] = Field(..., min_length=1)

class BookingOut(BaseModel):
    id: int
    user_id: UUID
    show_id: int
    seat_numbers: list[str]
    status: BookingStatus
    booked_at: datetime

    model_config = ConfigDict(from_attributes=True)
