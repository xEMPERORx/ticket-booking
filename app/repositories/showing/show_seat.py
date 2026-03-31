from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import SeatMaster, ShowSeat


class ShowSeatRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_show_seat_rows(self, show_id: int):
        query = (
            select(SeatMaster.seat_number, ShowSeat.id, ShowSeat.is_reserved)
            .join(ShowSeat, ShowSeat.seat_master_id == SeatMaster.id)
            .where(ShowSeat.show_id == show_id)
        )
        result = await self.db.execute(query)
        return result.all()
