from sqlalchemy import Boolean, Column,String,DateTime,ForeignKey,Integer,Table,String, ForeignKey,Enum, UniqueConstraint, Numeric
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
    password: Mapped[str] = mapped_column(String, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Relationships
    roles = relationship("Role", secondary=user_roles, back_populates="users")
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="user")


class Movie(Base):
    __tablename__ = "movies"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    duration_mins: Mapped[int] = mapped_column()
    language: Mapped[str] = mapped_column(String(50))
    genre: Mapped[str] = mapped_column(String(100))
    rating: Mapped[str] = mapped_column(String(10))

    # Relationships
    shows: Mapped[list["Show"]] = relationship("Show", back_populates="movie")


class Theater(Base):
    __tablename__ = "theaters"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(100), index=True)
    address: Mapped[str] = mapped_column(String(500))

    # Relationships
    screens: Mapped[list["Screen"]] = relationship("Screen", back_populates="theater")
    shows: Mapped[list["Show"]] = relationship("Show", back_populates="theater")


class Screen(Base):
    __tablename__ = "screens"
    id: Mapped[int] = mapped_column(primary_key=True)
    theater_id: Mapped[int] = mapped_column(ForeignKey("theaters.id"))
    screen_no: Mapped[int] = mapped_column()
    capacity: Mapped[int] = mapped_column()

    # Relationships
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

    # Relationships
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

    # Relationships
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

    # Relationships
    show: Mapped["Show"] = relationship("Show", back_populates="show_seats")
    seat_master: Mapped["SeatMaster"] = relationship("SeatMaster", back_populates="show_seats")
    booking: Mapped["Booking"] = relationship("Booking", back_populates="seat")

    __table_args__ = (UniqueConstraint('show_id', 'seat_master_id', name='_show_seat_uc'),)


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id"))
    seat_id: Mapped[int] = mapped_column(ForeignKey("show_seats.id"))
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), default=BookingStatus.CONFIRMED)
    booked_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="bookings")
    show: Mapped["Show"] = relationship("Show", back_populates="bookings")
    seat: Mapped["ShowSeat"] = relationship("ShowSeat", back_populates="booking")
