import uuid

from sqlalchemy import Select, and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import Booking, BookingSeat, BookingStatus, IdempotencyKey, Movie, SeatMaster, Show, ShowSeat, User


class BookingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def reserve_show_seat(self, show_seat_id: int) -> int | None:
        stmt = (
            update(ShowSeat)
            .where(and_(ShowSeat.id == show_seat_id, ShowSeat.is_reserved == False))
            .values(is_reserved=True)
            .returning(ShowSeat.id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_booking(self, user_id: uuid.UUID, show_id: int) -> Booking:
        booking = Booking(
            user_id=user_id,
            show_id=show_id,
            status=BookingStatus.CONFIRMED,
        )
        self.db.add(booking)
        await self.db.flush()
        return booking

    async def get_user_email(self, user_id: uuid.UUID) -> str | None:
        user_res = await self.db.execute(select(User.email).where(User.id == user_id))
        return user_res.scalar()

    async def get_show_mail_payload(self, show_id: int):
        show_query = (
            select(Show.start_time, Show.base_price, Movie.title)
            .join(Movie, Movie.id == Show.movie_id)
            .where(Show.id == show_id)
        )
        show_res = await self.db.execute(show_query)
        return show_res.fetchone()

    async def add_booking_seats(self, booking_id: int, show_seat_ids: list[int]) -> None:
        self.db.add_all(
            [
                BookingSeat(booking_id=booking_id, show_seat_id=show_seat_id)
                for show_seat_id in show_seat_ids
            ]
        )
        await self.db.flush()

    async def get_booking_seat_numbers(self, booking_id: int) -> list[str]:
        query = (
            select(SeatMaster.seat_number)
            .join(ShowSeat, ShowSeat.seat_master_id == SeatMaster.id)
            .join(BookingSeat, BookingSeat.show_seat_id == ShowSeat.id)
            .where(BookingSeat.booking_id == booking_id)
            .order_by(SeatMaster.row_label, SeatMaster.column_no)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_booking_by_id(self,id):
        return await self.db.scalar(select(Booking).where(Booking.id == id))

    async def commit(self) -> None:
        await self.db.commit()

    async def flush(self) -> None:
        await self.db.flush()


    async def refresh_booking(self, booking: Booking) -> None:
        await self.db.refresh(booking)

    async def rollback(self) -> None:
        await self.db.rollback()

    async def get_idempotency_record(self, key: str):
        result = await self.db.execute(
            select(IdempotencyKey).filter_by(key=key)
        )
        return result.scalar_one_or_none()

    async def create_idempotency_lock(self, key: str, request_hash: str):
        record = IdempotencyKey(
            key=key,
            request_hash=request_hash,
            status="STARTED"
        )
        self.db.add(record)

    async def update_idempotency_success(self, key: str, booking_id: int):
        await self.db.execute(
            update(IdempotencyKey)
            .where(IdempotencyKey.key == key)
            .values(booking_id=booking_id, status="COMPLETED")
        )
