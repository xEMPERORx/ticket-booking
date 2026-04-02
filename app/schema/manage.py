from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional

# --- MOVIE ---
class MovieBase(BaseModel):
    title: str
    duration_mins: int
    language: str
    genre: str
    rating: str

class MovieCreate(MovieBase):
    pass

class MovieUpdate(BaseModel):
    title: Optional[str] = None
    duration_mins: Optional[int] = None
    language: Optional[str] = None
    genre: Optional[str] = None
    rating: Optional[str] = None

class MovieOut(MovieBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- THEATER ---
class TheaterBase(BaseModel):
    name: str
    city: str
    address: str

class TheaterCreate(TheaterBase):
    pass

class TheaterOut(TheaterBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class TheaterUpdate(BaseModel):
    name: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None

# --- SCREEN & SEAT MASTER ---
class ScreenCreate(BaseModel):
    theater_id: int
    screen_no: int
    capacity: int

class ScreenOut(BaseModel):
    theater_id: int
    screen_no: int
    capacity: int
    model_config = ConfigDict(from_attributes=True)

class ScreenUpdate(BaseModel):
    theater_id: Optional[int] = None
    screen_no: Optional[int] = None
    capacity: Optional[int] = None




class SeatMasterBase(BaseModel):
    seat_number: str = Field(..., examples=["A1", "A2"])
    row_label: str = Field(..., examples=["A", "B"])
    column_no: int = Field(..., gt=0)
    seat_type: str = Field(default="SILVER", description="SILVER, GOLD, or PLATINUM")


class SeatMasterCreate(SeatMasterBase):
    screen_id: int


class SeatMasterUpdate(BaseModel):
    seat_number: Optional[str] = None
    row_label: Optional[str] = None
    column_no: Optional[int] = None
    seat_type: Optional[str] = None


class SeatMasterOut(SeatMasterBase):
    id: int
    screen_id: int

    model_config = ConfigDict(from_attributes=True)
