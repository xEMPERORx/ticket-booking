from fastapi import HTTPException
from app.models.db_model import User
from app.repositories.showing.show import ShowRepository
from app.schema.showing import ShowCreate, ShowUpdate
from app.services.manage.sync import SyncService


class ShowService:
    def __init__(self, repo: ShowRepository, sync_service: SyncService):
        self.repo = repo
        self.sync_service = sync_service

    async def create_show(self, show_data: ShowCreate,current_user:User):
        """Adds a show and checks for screen availability/overlaps"""

        # is_admin = await self.repo.is_theater_admin(current_user.id, show_data.theater_id)

        # if not is_admin:
        #     raise HTTPException(
        #         status_code=403,
        #         detail="Access Denied: You do not have admin rights for this theater."
        #     )

        screen_exists = await self.repo.screen_exists(show_data.screen_id)
        if not screen_exists:
            raise HTTPException(status_code=404, detail="Screen not found")

        start_naive = show_data.start_time.replace(tzinfo=None)
        end_naive = show_data.end_time.replace(tzinfo=None)

        has_overlap = await self.repo.has_time_overlap(
            show_data.screen_id,
            start_naive,
            end_naive,
        )
        if has_overlap:
            raise HTTPException(
                status_code=400,
                detail="Screen is already occupied during this time slot"
            )

        try:
            new_show = await self.repo.create(show_data, start_naive, end_naive)
            await self.sync_service.initialize_show_inventory(new_show.id, new_show.screen_id)

            return new_show
        except Exception as e:
            await self.repo.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to create show: {str(e)}")


    async def get_show_by_id(self, show_id: int):
        """Fetche the show by there id"""
        show = await self.repo.get_by_id(show_id)
        if not show:
            raise HTTPException(status_code=404, detail="Show not found")
        return show



    async def list_shows_by_theater(self, theater_id: int):
        """Fetches all scheduled shows for a specific theater"""
        return await self.repo.list_by_theater(theater_id)



    async def update_show(self, show_id: int, show_data: ShowUpdate):
        """Update the show """
        db_show = await self.get_show_by_id(show_id)

        update_data = show_data.model_dump(exclude_unset=True)
        return await self.repo.update(db_show, update_data)
