from typing import List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.db_model import Screen, SeatMaster
from app.schema.manage import SeatMasterCreate


class SeatMasterRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def screen_exists(self, screen_id: int) -> bool:
        screen = await self.db.scalar(select(Screen).where(Screen.id == screen_id))
        return screen is not None

    async def get_screen_by_id(self, screen_id: int) -> Screen | None:
        return await self.db.scalar(select(Screen).where(Screen.id == screen_id))

    async def create(self, seat_data: SeatMasterCreate) -> SeatMaster:
        seat = SeatMaster(**seat_data.model_dump())
        self.db.add(seat)
        await self.db.commit()
        await self.db.refresh(seat)
        return seat

    async def bulk_create(self, seats: List[SeatMasterCreate]) -> int:
        new_seats = [SeatMaster(**s.model_dump()) for s in seats]
        self.db.add_all(new_seats)
        await self.db.commit()
        return len(new_seats)

    async def list_by_screen(self, screen_id: int) -> list[SeatMaster]:
        result = await self.db.execute(
            select(SeatMaster)
            .options(joinedload(SeatMaster.screen))
            .where(SeatMaster.screen_id == screen_id)
            .order_by(SeatMaster.row_label, SeatMaster.column_no)
        )
        return result.scalars().unique().all()

    async def count_by_screen(self, screen_id: int) -> int:
        result = await self.db.execute(
            select(func.count(SeatMaster.id)).where(SeatMaster.screen_id == screen_id)
        )
        return int(result.scalar_one())

    async def get_by_id(self, seat_id: int) -> SeatMaster | None:
        return await self.db.scalar(select(SeatMaster).where(SeatMaster.id == seat_id))

    async def update(self, seat: SeatMaster, update_data: dict) -> SeatMaster:
        for key, value in update_data.items():
            setattr(seat, key, value)
        await self.db.commit()
        await self.db.refresh(seat)
        return seat
