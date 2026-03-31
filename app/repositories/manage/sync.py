from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import SeatMaster, ShowSeat


class SyncRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_physical_seats(self, screen_id: int):
        result = await self.db.scalars(select(SeatMaster).where(SeatMaster.screen_id == screen_id))
        return result.all()

    async def create_show_seats(self, show_id: int, seat_ids: list[int]) -> int:
        postgres_show_seats = [
            ShowSeat(show_id=show_id, seat_master_id=seat_id, is_reserved=False, version=1)
            for seat_id in seat_ids
        ]
        self.db.add_all(postgres_show_seats)
        await self.db.commit()
        return len(postgres_show_seats)

    async def get_show_seat_rows(self, show_id: int):
        query = (
            select(SeatMaster.seat_number, ShowSeat.id, ShowSeat.is_reserved)
            .join(ShowSeat, ShowSeat.seat_master_id == SeatMaster.id)
            .where(ShowSeat.show_id == show_id)
        )
        result = await self.db.execute(query)
        return result.all()
