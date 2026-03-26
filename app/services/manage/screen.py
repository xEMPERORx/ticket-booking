from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from app.models.db_model import Screen, Theater
from app.schema.manage import ScreenCreate, ScreenUpdate

class ScreenService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_screen(self, screen_data: ScreenCreate):
        """Business logic for creating a Screen"""
        theater_check = await self.db.scalar(select(Theater).where(Theater.id == screen_data.theater_id))
        if not theater_check:
            raise HTTPException(status_code=404, detail=f"Theater with id {screen_data.theater_id} not found")

        try:
            new_screen = Screen(
                theater_id=screen_data.theater_id,
                screen_no=screen_data.screen_no,
                capacity=screen_data.capacity
            )
            self.db.add(new_screen)
            await self.db.commit()
            await self.db.refresh(new_screen)
            return new_screen
        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(status_code=400, detail="Database integrity error. Check if screen number is unique for this theater.")


    async def get_screen_by_id(self, screen_id: int):
        """Business logic for fetching single Screen"""
        result = await self.db.scalar(select(Screen).where(Screen.id == screen_id))

        if not result:
            raise HTTPException(status_code=404, detail="Screen not found")
        return result



    async def update_screen(self, screen_id: int, screen_data: ScreenUpdate):
        """Business logic for updatng a Screen"""
        db_screen = await self.get_screen_by_id(screen_id)
        update_data = screen_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_screen, key, value)

        try:
            await self.db.commit()
            await self.db.refresh(db_screen)
            return db_screen
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=500, detail=f"An error occurred during update: {str(e)}")


    async def list_screens_by_theater(self, theater_id: int):
        """Business logic for fetching Screen by theater"""
        result = await self.db.scalars(select(Screen).where(Screen.theater_id == theater_id))
        return result
