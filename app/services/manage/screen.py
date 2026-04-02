from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from app.repositories.manage.screen import ScreenRepository
from app.schema.manage import ScreenCreate, ScreenUpdate

class ScreenService:

    def __init__(self, repo: ScreenRepository):
        self.repo = repo

    async def create_screen(self, screen_data: ScreenCreate):
        """Business logic for creating a Screen"""
        theater_exists = await self.repo.theater_exists(screen_data.theater_id)
        if not theater_exists:
            raise HTTPException(status_code=404, detail=f"Theater with id {screen_data.theater_id} not found")

        try:
            return await self.repo.create(screen_data)
        except IntegrityError:
            raise HTTPException(status_code=400, detail="Database integrity error. Check if screen number is unique for this theater.")


    async def get_screen_by_id(self, screen_id: int):
        """Business logic for fetching single Screen"""
        result = await self.repo.get_by_id(screen_id)

        if not result:
            raise HTTPException(status_code=404, detail="Screen not found")
        return result



    async def update_screen(self, screen_id: int, screen_data: ScreenUpdate):
        """Business logic for updatng a Screen"""
        db_screen = await self.get_screen_by_id(screen_id)
        update_data = screen_data.model_dump(exclude_unset=True)

        try:
            return await self.repo.update(db_screen, update_data)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An error occurred during update: {str(e)}")


    async def list_screens_by_theater(self, theater_id: int):
        """Business logic for fetching Screen by theater"""
        return await self.repo.list_by_theater(theater_id)
