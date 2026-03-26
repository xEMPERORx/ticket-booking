from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from fastapi import HTTPException
from app.models.db_model import Show, Screen
from app.schema.showing import ShowCreate, ShowUpdate
from app.services.manage.sync import SyncService
from app.database.redis_db import redis_connect
class ShowService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = redis_connect()

    async def create_show(self, show_data: ShowCreate):
        """Adds a show and checks for screen availability/overlaps"""

        screen_result = await self.db.scalar(select(Screen).where(Screen.id == show_data.screen_id))
        if not screen_result:
            raise HTTPException(status_code=404, detail="Screen not found")

        start_naive = show_data.start_time.replace(tzinfo=None)
        end_naive = show_data.end_time.replace(tzinfo=None)


        overlap_query = select(Show).where(
            and_(
                Show.screen_id == show_data.screen_id,
                or_(
                    and_(Show.start_time <= start_naive, Show.end_time > start_naive),
                    and_(Show.start_time < end_naive, Show.end_time >= end_naive)
                )
            )
        )
        overlap_result = await self.db.scalar(overlap_query)
        if overlap_result:
            raise HTTPException(
                status_code=400,
                detail="Screen is already occupied during this time slot"
            )

        try:
            new_show = Show(
                movie_id=show_data.movie_id,
                theater_id=show_data.theater_id,
                screen_id=show_data.screen_id,
                start_time=start_naive,
                end_time=end_naive,
                base_price=show_data.base_price
            )
            self.db.add(new_show)
            await self.db.commit()
            await self.db.refresh(new_show)

            sync_service = SyncService(self.db, self.redis)
            await sync_service.initialize_show_inventory(new_show.id, new_show.screen_id)

            return new_show
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to create show: {str(e)}")


    async def get_show_by_id(self, show_id: int):
        """Fetche the show by there id"""
        result = await self.db.execute(select(Show).where(Show.id == show_id))
        show = result.scalars().first()
        if not show:
            raise HTTPException(status_code=404, detail="Show not found")
        return show



    async def list_shows_by_theater(self, theater_id: int):
        """Fetches all scheduled shows for a specific theater"""
        result = await self.db.execute(
            select(Show).where(Show.theater_id == theater_id).order_by(Show.start_time)
        )
        return result.scalars().all()



    async def update_show(self, show_id: int, show_data: ShowUpdate):
        """Update the show """
        db_show = await self.get_show_by_id(show_id)

        for key, value in show_data.model_dump(exclude_unset=True).items():
            setattr(db_show, key, value)

        await self.db.commit()
        await self.db.refresh(db_show)
        return db_show
