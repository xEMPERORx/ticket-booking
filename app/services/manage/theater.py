from fastapi import HTTPException,status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.esclient import es_client
from app.models.db_model import Theater
from app.schema.manage import TheaterCreate, TheaterUpdate


class TheaterService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_theater(self, theater_data: TheaterCreate):
        """Adds a new physical theater location"""
        new_theater = Theater(
            name=theater_data.name,
            city=theater_data.city,
            address=theater_data.address
        )
        self.db.add(new_theater)
        await self.db.commit()
        await self.db.refresh(new_theater)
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

    async def get_theater_by_id(self, theater_id: int):
        """Fetches a specific theater"""
        result = await self.db.scalar(
            select(Theater).where(Theater.id == theater_id)
        )
        if not result:
            raise HTTPException(status_code=404, detail="Theater not found")
        return result

    async def get_theaters_by_city(self, city: str):
        """Fetches all theaters in a specific city (uses the index you created)"""
        result = await self.db.scalars(
            select(Theater).where(Theater.city.ilike(city))
        )
        return result

    async def list_all_theaters(self, skip: int = 0, limit: int = 20):
        """General listing of all theaters"""
        result = await self.db.scalars(
            select(Theater).offset(skip).limit(limit)
        )
        return result

    async def update_theater(self, theater_id: int, theater_data: TheaterUpdate):
        """Update a theater record"""

        db_theater = await self.get_theater_by_id(theater_id)
        if not db_theater:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Theater not found"
            )

        update_data = theater_data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(db_theater, key, value)

        await self.db.commit()
        await self.db.refresh(db_theater)
        return db_theater
