from datetime import datetime
from decimal import Decimal
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.db_model import BookingStatus, EventFormat, LiveEventType


class EventBase(BaseModel):
    title: str
    performer: Optional[str] = None
    event_type: LiveEventType
    description: Optional[str] = None


class EventCreate(EventBase):
    pass


class EventUpdate(BaseModel):
    title: Optional[str] = None
    performer: Optional[str] = None
    event_type: Optional[LiveEventType] = None
    description: Optional[str] = None


class EventOut(EventBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class EventShowBase(BaseModel):
    event_id: int
    venue_id: int
    screen_id: Optional[int] = None
    start_time: datetime
    end_time: datetime
    total_show_capacity: int = Field(..., gt=0)
    event_format: EventFormat
    base_price: Optional[Decimal] = Field(default=None, gt=0)


class EventShowCreate(EventShowBase):
    @field_validator("end_time")
    @classmethod
    def check_time_order(cls, value: datetime, info):
        if "start_time" in info.data and value <= info.data["start_time"]:
            raise ValueError("end_time must be after start_time")
        return value


class EventShowUpdate(BaseModel):
    event_id: Optional[int] = None
    venue_id: Optional[int] = None
    screen_id: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    total_show_capacity: Optional[int] = Field(default=None, gt=0)
    event_format: Optional[EventFormat] = None
    base_price: Optional[Decimal] = Field(default=None, gt=0)
    is_active: Optional[bool] = None


class EventShowOut(EventShowBase):
    id: int
    is_active: bool
    model_config = ConfigDict(from_attributes=True)


class EventSectionBase(BaseModel):
    event_show_id: int
    name: str
    total_capacity: int = Field(..., gt=0)
    available_inventory: Optional[int] = Field(default=None, ge=0)
    price: Decimal = Field(..., gt=0)


class EventSectionCreate(EventSectionBase):
    pass


class EventSectionUpdate(BaseModel):
    name: Optional[str] = None
    total_capacity: Optional[int] = Field(default=None, gt=0)
    available_inventory: Optional[int] = Field(default=None, ge=0)
    price: Optional[Decimal] = Field(default=None, gt=0)


class EventSectionOut(EventSectionBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class EventShowSeatOut(BaseModel):
    id: int
    event_show_id: int
    seat_master_id: int
    seat_number: str
    row_label: str
    column_no: int
    seat_type: str
    is_reserved: bool

    model_config = ConfigDict(from_attributes=True)


class EventSectionBookingCreate(BaseModel):
    event_show_id: int
    section_id: int
    quantity: int = Field(..., gt=0)


class EventSeatBookingCreate(BaseModel):
    event_show_id: int
    seat_numbers: list[str] = Field(..., min_length=1)


class EventBookingOut(BaseModel):
    id: int
    user_id: uuid.UUID
    event_show_id: int
    section_id: Optional[int] = None
    quantity: int
    total_amount: Decimal
    status: BookingStatus
    booked_at: datetime

    model_config = ConfigDict(from_attributes=True)
