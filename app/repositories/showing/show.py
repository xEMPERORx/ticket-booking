from datetime import datetime
import uuid
from app.models.db_model import venuadmin
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import Screen, Show
from app.schema.showing import ShowCreate


class ShowRepository:
    def __init__(self, db: AsyncSession):
        self.db = db


    async def screen_exists(self, screen_id: int) -> bool:
        screen = await self.db.scalar(select(Screen).where(Screen.id == screen_id))
        return screen is not None

    async def has_time_overlap(self, screen_id: int, start_time: datetime, end_time: datetime) -> bool:
        overlap_query = select(Show).where(
            and_(
                Show.screen_id == screen_id,
                or_(
                    and_(Show.start_time <= start_time, Show.end_time > start_time),
                    and_(Show.start_time < end_time, Show.end_time >= end_time),
                ),
            )
        )
        return await self.db.scalar(overlap_query) is not None

    async def create(self, show_data: ShowCreate, start_naive: datetime, end_naive: datetime) -> Show:
        show = Show(
            movie_id=show_data.movie_id,
            theater_id=show_data.theater_id,
            screen_id=show_data.screen_id,
            start_time=start_naive,
            end_time=end_naive,
            base_price=show_data.base_price,
        )
        self.db.add(show)
        await self.db.commit()
        await self.db.refresh(show)
        return show

    async def get_by_id(self, show_id: int) -> Show | None:
        return await self.db.scalar(select(Show).where(Show.id == show_id))

    async def list_by_theater(self, theater_id: int) -> list[Show]:
        result = await self.db.execute(
            select(Show).where(Show.theater_id == theater_id).order_by(Show.start_time)
        )
        return result.scalars().all()

    async def update(self, show: Show, update_data: dict) -> Show:
        for key, value in update_data.items():
            setattr(show, key, value)
        await self.db.commit()
        await self.db.refresh(show)
        return show

    async def rollback(self) -> None:
        await self.db.rollback()
