from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped,mapped_column,relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database.db import Base
from datetime import datetime
import uuid
import enum

user_roles = Table('user_roles', Base.metadata,
            Column('user_id',UUID(as_uuid=True), ForeignKey('users.id'), primary_key=True),
            Column('role_id', Integer, ForeignKey('roles.id'), primary_key=True)
)

role_permissions = Table('role_permissions', Base.metadata,
                Column('role_id', Integer, ForeignKey('roles.id'), primary_key=True),
                Column('permission_id', Integer, ForeignKey('permissions.id'), primary_key=True)
)

venuadmin = Table('venuadmin',Base.metadata,
            Column('theater_id',Integer,ForeignKey('theaters.id'),primary_key=True),
            Column('user_id',UUID,ForeignKey('users.id'),primary_key=True)
)

class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"




### Auth tables

class RefreshToken(Base):
    __tablename__ = 'refreshtoken'
    token: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False)

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles")
    users = relationship("User", secondary=user_roles, back_populates="roles")


class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")



### Movie and ticket tables

class User(Base):
    __tablename__ = 'users'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


    roles = relationship("Role", secondary=user_roles, back_populates="users")
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="user")
    event_bookings: Mapped[list["EventBooking"]] = relationship("EventBooking", back_populates="user")
    managed_theaters: Mapped[list["Theater"]] = relationship(
        "Theater", secondary=venuadmin, back_populates="admins"
    )

class Movie(Base):
    __tablename__ = "movies"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    duration_mins: Mapped[int] = mapped_column()
    language: Mapped[str] = mapped_column(String(50))
    genre: Mapped[str] = mapped_column(String(100))
    rating: Mapped[str] = mapped_column(String(10))

    shows: Mapped[list["Show"]] = relationship("Show", back_populates="movie")


class Theater(Base):
    __tablename__ = "theaters"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(100), index=True)
    address: Mapped[str] = mapped_column(String(500))

    screens: Mapped[list["Screen"]] = relationship("Screen", back_populates="theater")
    shows: Mapped[list["Show"]] = relationship("Show", back_populates="theater")
    admins: Mapped[list["User"]] = relationship(
        "User", secondary=venuadmin, back_populates="managed_theaters"
    )


class Screen(Base):
    __tablename__ = "screens"
    id: Mapped[int] = mapped_column(primary_key=True)
    theater_id: Mapped[int] = mapped_column(ForeignKey("theaters.id"))
    screen_no: Mapped[int] = mapped_column()
    capacity: Mapped[int] = mapped_column()

    theater: Mapped["Theater"] = relationship("Theater", back_populates="screens")
    seats: Mapped[list["SeatMaster"]] = relationship("SeatMaster", back_populates="screen")
    shows: Mapped[list["Show"]] = relationship("Show", back_populates="screen")


class SeatMaster(Base):
    __tablename__ = "seat_master"
    id: Mapped[int] = mapped_column(primary_key=True)
    screen_id: Mapped[int] = mapped_column(ForeignKey("screens.id"))
    seat_number: Mapped[str] = mapped_column(String(10))
    row_label: Mapped[str] = mapped_column(String(2))
    column_no: Mapped[int] = mapped_column()
    seat_type: Mapped[str] = mapped_column(String(20), default="SILVER")

    screen: Mapped["Screen"] = relationship("Screen", back_populates="seats")
    show_seats: Mapped[list["ShowSeat"]] = relationship("ShowSeat", back_populates="seat_master")


class Show(Base):
    __tablename__ = "shows"
    id: Mapped[int] = mapped_column(primary_key=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id"))
    theater_id: Mapped[int] = mapped_column(ForeignKey("theaters.id"))
    screen_id: Mapped[int] = mapped_column(ForeignKey("screens.id"))
    start_time: Mapped[datetime] = mapped_column(index=True)
    end_time: Mapped[datetime] = mapped_column()
    base_price: Mapped[float] = mapped_column(Numeric(10, 2))

    movie: Mapped["Movie"] = relationship("Movie", back_populates="shows")
    theater: Mapped["Theater"] = relationship("Theater", back_populates="shows")
    screen: Mapped["Screen"] = relationship("Screen", back_populates="shows")
    show_seats: Mapped[list["ShowSeat"]] = relationship("ShowSeat", back_populates="show")
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="show")


class ShowSeat(Base):
    __tablename__ = "show_seats"
    id: Mapped[int] = mapped_column(primary_key=True)
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id"))
    seat_master_id: Mapped[int] = mapped_column(ForeignKey("seat_master.id"))
    is_reserved: Mapped[bool] = mapped_column(default=False)
    version: Mapped[int] = mapped_column(default=1)

    show: Mapped["Show"] = relationship("Show", back_populates="show_seats")
    seat_master: Mapped["SeatMaster"] = relationship("SeatMaster", back_populates="show_seats")
    booking_links: Mapped[list["BookingSeat"]] = relationship("BookingSeat", back_populates="show_seat")

    __table_args__ = (UniqueConstraint('show_id', 'seat_master_id', name='_show_seat_uc'),)


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id"))
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.CONFIRMED)
    booked_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", back_populates="bookings")
    show: Mapped["Show"] = relationship("Show", back_populates="bookings")
    seats: Mapped[list["BookingSeat"]] = relationship("BookingSeat", back_populates="booking", cascade="all, delete-orphan")


class BookingSeat(Base):
    __tablename__ = "booking_seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False)
    show_seat_id: Mapped[int] = mapped_column(ForeignKey("show_seats.id"), nullable=False)

    booking: Mapped["Booking"] = relationship("Booking", back_populates="seats")
    show_seat: Mapped["ShowSeat"] = relationship("ShowSeat", back_populates="booking_links")

    __table_args__ = (UniqueConstraint("show_seat_id", name="uq_booking_seat_show_seat"),)



class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="STARTED")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)





## Event booking
class LiveEventType(str, enum.Enum):
    COMEDY = "comedy"
    GARBA = "garba"
    CONCERT = "concert"
    SPORTS = "sports"
    OTHER = "other"


class EventFormat(str, enum.Enum):
    SEATED = "seated"
    STANDING = "standing"

class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    performer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    event_type: Mapped[LiveEventType] = mapped_column(Enum(LiveEventType), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    shows: Mapped[list["EventShow"]] = relationship("EventShow", back_populates="event")


class EventShow(Base):
    __tablename__ = "event_shows"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), nullable=False)
    venue_id: Mapped[int] = mapped_column(ForeignKey("theaters.id"), nullable=False)
    screen_id: Mapped[int | None] = mapped_column(ForeignKey("screens.id"), nullable=True)
    start_time: Mapped[datetime] = mapped_column(index=True)
    end_time: Mapped[datetime] = mapped_column()
    total_show_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    event_format: Mapped[EventFormat] = mapped_column(Enum(EventFormat), nullable=False)
    base_price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    event: Mapped["Event"] = relationship("Event", back_populates="shows")
    theater: Mapped["Theater"] = relationship("Theater")
    screen: Mapped["Screen"] = relationship("Screen")
    sections: Mapped[list["EventSection"]] = relationship("EventSection", back_populates="event_show")
    show_seats: Mapped[list["EventShowSeat"]] = relationship("EventShowSeat", back_populates="event_show")
    bookings: Mapped[list["EventBooking"]] = relationship("EventBooking", back_populates="event_show")

    __table_args__ = (
        CheckConstraint("total_show_capacity > 0", name="ck_event_show_total_capacity_positive"),
    )


class EventSection(Base):
    __tablename__ = "event_sections"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_show_id: Mapped[int] = mapped_column(ForeignKey("event_shows.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    total_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    available_inventory: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    event_show: Mapped["EventShow"] = relationship("EventShow", back_populates="sections")
    bookings: Mapped[list["EventBooking"]] = relationship("EventBooking", back_populates="section")



class EventShowSeat(Base):
    __tablename__ = "event_show_seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_show_id: Mapped[int] = mapped_column(ForeignKey("event_shows.id"), nullable=False)
    seat_master_id: Mapped[int] = mapped_column(ForeignKey("seat_master.id"), nullable=False)
    is_reserved: Mapped[bool] = mapped_column(default=False)
    version: Mapped[int] = mapped_column(default=1)

    event_show: Mapped["EventShow"] = relationship("EventShow", back_populates="show_seats")
    seat_master: Mapped["SeatMaster"] = relationship("SeatMaster")
    booking_links: Mapped[list["EventBookingSeat"]] = relationship("EventBookingSeat", back_populates="event_show_seat")

    __table_args__ = (UniqueConstraint("event_show_id", "seat_master_id", name="uq_event_show_seat"),)


class EventBooking(Base):
    __tablename__ = "event_bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    event_show_id: Mapped[int] = mapped_column(ForeignKey("event_shows.id"), nullable=False)
    section_id: Mapped[int | None] = mapped_column(ForeignKey("event_sections.id"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.PENDING)
    booked_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", back_populates="event_bookings")
    event_show: Mapped["EventShow"] = relationship("EventShow", back_populates="bookings")
    section: Mapped["EventSection"] = relationship("EventSection", back_populates="bookings")
    seats: Mapped[list["EventBookingSeat"]] = relationship("EventBookingSeat", back_populates="booking")



class EventBookingSeat(Base):
    __tablename__ = "event_booking_seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("event_bookings.id"), nullable=False)
    event_show_seat_id: Mapped[int] = mapped_column(ForeignKey("event_show_seats.id"), nullable=False)

    booking: Mapped["EventBooking"] = relationship("EventBooking", back_populates="seats")
    event_show_seat: Mapped["EventShowSeat"] = relationship("EventShowSeat", back_populates="booking_links")






class EmailTemplateConfig(Base):
    __tablename__ = "email_template_configs"

    slug = Column(String, primary_key=True, index=True)
    title = Column(String)
    eyebrow = Column(String)
    headline = Column(String)
    subtext = Column(Text)
    footer_line = Column(String)
    footer_note = Column(String)
    accent_start = Column(String)
    accent_end = Column(String)
    cta_label = Column(String, nullable=True)
