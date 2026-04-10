from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.db_model import Theater, User
from app.schema.manage import TheaterCreate


class TheaterRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, theater_data: TheaterCreate) -> Theater:
        theater = Theater(
            name=theater_data.name,
            city=theater_data.city,
            address=theater_data.address,
        )
        self.db.add(theater)
        await self.db.commit()
        await self.db.refresh(theater)
        return theater

    async def add_venueadmin(self,user_id,theater_id):
        user_stmt = (
        select(User)
        .options(selectinload(User.managed_theaters))
        .where(User.id == user_id)
        )
        user_result = await self.db.execute(user_stmt)
        user = user_result.scalar_one_or_none()

        theater_stmt = select(Theater).where(Theater.id == theater_id)
        theater_result = await self.db.execute(theater_stmt)
        theater = theater_result.scalar_one_or_none()

        if not user or not theater:
            raise ValueError("User or Theater not found")
        
        if theater not in user.managed_theaters:
            user.managed_theaters.append(theater)

        await self.db.commit()
        await self.db.refresh(user)
        return user


    async def get_by_id(self, theater_id: int) -> Theater | None:
        return await self.db.scalar(select(Theater).where(Theater.id == theater_id))

    async def list_all(self, skip: int = 0, limit: int = 20):
        result = await self.db.scalars(select(Theater).offset(skip).limit(limit))
        return result.all()

    async def list_by_city(self, city: str):
        result = await self.db.scalars(select(Theater).where(Theater.city.ilike(city)))
        return result.all()

    async def update(self, theater: Theater, update_data: dict) -> Theater:
        for key, value in update_data.items():
            setattr(theater, key, value)

        await self.db.commit()
        await self.db.refresh(theater)
        return theater
