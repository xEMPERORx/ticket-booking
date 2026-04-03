from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import EventShowSeat, SeatMaster


class EventShowSeatRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_event_show_seat_rows(self, event_show_id: int):
        query = (
            select(SeatMaster.seat_number, EventShowSeat.id, EventShowSeat.is_reserved)
            .join(EventShowSeat, EventShowSeat.seat_master_id == SeatMaster.id)
            .where(EventShowSeat.event_show_id == event_show_id)
        )
        result = await self.db.execute(query)
        return result.all()

    async def get_event_show_seat_by_number(self, event_show_id: int, seat_number: str):
        query = (
            select(EventShowSeat)
            .join(SeatMaster, SeatMaster.id == EventShowSeat.seat_master_id)
            .where(
                EventShowSeat.event_show_id == event_show_id,
                SeatMaster.seat_number == seat_number,
            )
        )
        return await self.db.scalar(query)
