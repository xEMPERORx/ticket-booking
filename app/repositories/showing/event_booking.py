import uuid

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import (
    BookingStatus,
    Event,
    EventBooking,
    EventBookingSeat,
    EventSection,
    EventShow,
    EventShowSeat,
    SeatMaster,
    Theater,
    User,
)


class EventBookingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def reserve_event_show_seat(self, event_show_seat_id: int) -> int | None:
        stmt = (
            update(EventShowSeat)
            .where(and_(EventShowSeat.id == event_show_seat_id, EventShowSeat.is_reserved == False))
            .values(is_reserved=True)
            .returning(EventShowSeat.id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def reserve_section_inventory(self, section_id: int, quantity: int) -> int | None:
        stmt = (
            update(EventSection)
            .where(and_(EventSection.id == section_id, EventSection.available_inventory >= quantity))
            .values(available_inventory=EventSection.available_inventory - quantity)
            .returning(EventSection.id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_section_booking(
        self,
        user_id: uuid.UUID,
        event_show_id: int,
        section_id: int,
        quantity: int,
        total_amount,
    ) -> EventBooking:
        booking = EventBooking(
            user_id=user_id,
            event_show_id=event_show_id,
            section_id=section_id,
            quantity=quantity,
            total_amount=total_amount,
            status=BookingStatus.CONFIRMED,
        )
        self.db.add(booking)
        await self.db.flush()
        return booking

    async def create_seated_booking(
        self,
        user_id: uuid.UUID,
        event_show_id: int,
        quantity: int,
        total_amount,
    ) -> EventBooking:
        booking = EventBooking(
            user_id=user_id,
            event_show_id=event_show_id,
            quantity=quantity,
            total_amount=total_amount,
            status=BookingStatus.CONFIRMED,
        )
        self.db.add(booking)
        await self.db.flush()
        return booking

    async def add_booking_seats(self, booking_id: int, event_show_seat_ids: list[int]) -> None:
        self.db.add_all(
            [
                EventBookingSeat(booking_id=booking_id, event_show_seat_id=seat_id)
                for seat_id in event_show_seat_ids
            ]
        )
        await self.db.flush()

    async def get_user_email(self, user_id: uuid.UUID) -> str | None:
        user_res = await self.db.execute(select(User.email).where(User.id == user_id))
        return user_res.scalar()

    async def get_event_show_payload(self, event_show_id: int):
        show_query = (
            select(
                EventShow.start_time,
                EventShow.end_time,
                EventShow.base_price,
                Event.title,
                Theater.name,
                Event.event_type,
                EventShow.event_format,
            )
            .join(Event, Event.id == EventShow.event_id)
            .join(Theater, Theater.id == EventShow.venue_id)
            .where(EventShow.id == event_show_id)
        )
        show_res = await self.db.execute(show_query)
        return show_res.fetchone()

    async def get_event_show_seat_rows(self, event_show_id: int):
        query = (
            select(SeatMaster.seat_number, EventShowSeat.id, EventShowSeat.is_reserved)
            .join(SeatMaster, SeatMaster.id == EventShowSeat.seat_master_id)
            .where(EventShowSeat.event_show_id == event_show_id)
        )
        result = await self.db.execute(query)
        return result.all()

    async def get_event_show(self, event_show_id: int) -> EventShow | None:
        return await self.db.scalar(select(EventShow).where(EventShow.id == event_show_id))

    async def get_section_payload(self, section_id: int):
        section_query = select(EventSection.name, EventSection.price, EventSection.event_show_id).where(
            EventSection.id == section_id
        )
        section_res = await self.db.execute(section_query)
        return section_res.fetchone()

    async def commit(self) -> None:
        await self.db.commit()

    async def refresh_booking(self, booking: EventBooking) -> None:
        await self.db.refresh(booking)

    async def rollback(self) -> None:
        await self.db.rollback()
