import uuid
from fastapi import HTTPException
from app.core.esclient import es_client
from app.repositories.manage.theater import TheaterRepository
from app.schema.manage import TheaterCreate, TheaterUpdate


class TheaterService:
    def __init__(self, repo: TheaterRepository):
        self.repo = repo

    async def create_theater(self, theater_data: TheaterCreate):
        """Adds a new physical theater location"""
        new_theater = await self.repo.create(theater_data)
        try:
            theater_doc = {
                "id": new_theater.id,
                "type": "theater",
                "name": new_theater.name,
                "city": new_theater.city,
                "address": new_theater.address
            }


            await es_client.index(
                index="search_index",
                id=f"theater_{new_theater.id}",
                document=theater_doc,
                refresh=True
            )

        except Exception as e:

            print(f"Failed to index theater {new_theater.name}: {e}")

        return new_theater

    async def venue_admin(self,user_id:uuid.UUID,theater_id:int):
        result = await self.repo.add_venueadmin(user_id, theater_id)
        return result

    async def get_theater_by_id(self, theater_id: int):
        """Fetches a specific theater"""
        result = await self.repo.get_by_id(theater_id)
        if not result:
            raise HTTPException(status_code=404, detail="Theater not found")
        return result

    async def get_theaters_by_city(self, city: str):
        """Fetches all theaters in a specific city (uses the index you created)"""
        return await self.repo.list_by_city(city)

    async def list_all_theaters(self, skip: int = 0, limit: int = 20):
        """General listing of all theaters"""
        return await self.repo.list_all(skip=skip, limit=limit)

    async def update_theater(self, theater_id: int, theater_data: TheaterUpdate):
        """Update a theater record"""

        db_theater = await self.get_theater_by_id(theater_id)
        update_data = theater_data.model_dump(exclude_unset=True)
        return await self.repo.update(db_theater, update_data)
