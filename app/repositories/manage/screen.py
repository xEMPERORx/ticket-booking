import uuid
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db_model import venuadmin
from app.models.db_model import Screen, SeatMaster, Theater
from app.schema.manage import ScreenCreate


class ScreenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, screen_data: ScreenCreate) -> Screen:
        screen = Screen(
            theater_id=screen_data.theater_id,
            screen_no=screen_data.screen_no,
            capacity=screen_data.capacity,
        )
        self.db.add(screen)
        await self.db.commit()
        await self.db.refresh(screen)
        return screen

    async def is_theater_admin(self, user_id: uuid.UUID, theater_id: int) -> bool:

        stmt = select(venuadmin).where(
            venuadmin.c.user_id == user_id,
            venuadmin.c.theater_id == theater_id
        )
        result = await self.db.execute(stmt)
        return result.first() is not None


    async def get_by_id(self, screen_id: int) -> Screen | None:
        return await self.db.scalar(select(Screen).where(Screen.id == screen_id))

    async def list_by_theater(self, theater_id: int):
        result = await self.db.scalars(select(Screen).where(Screen.theater_id == theater_id))
        return result.all()

    async def theater_exists(self, theater_id: int) -> bool:
        theater = await self.db.scalar(select(Theater).where(Theater.id == theater_id))
        return theater is not None

    async def count_seats(self, screen_id: int) -> int:
        result = await self.db.execute(
            select(func.count(SeatMaster.id)).where(SeatMaster.screen_id == screen_id)
        )
        return int(result.scalar_one())

    async def update(self, screen: Screen, update_data: dict) -> Screen:
        for key, value in update_data.items():
            setattr(screen, key, value)

        await self.db.commit()
        await self.db.refresh(screen)
        return screen
