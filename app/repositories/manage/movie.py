from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import Movie
from app.schema.manage import MovieCreate


class MovieRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, movie_data: MovieCreate) -> Movie:
        movie = Movie(
            title=movie_data.title,
            duration_mins=movie_data.duration_mins,
            language=movie_data.language,
            genre=movie_data.genre,
            rating=movie_data.rating,
        )
        self.db.add(movie)
        await self.db.commit()
        await self.db.refresh(movie)
        return movie

    async def get_by_id(self, movie_id: int) -> Movie | None:
        return await self.db.scalar(select(Movie).where(Movie.id == movie_id))

    async def list_all(self, skip: int = 0, limit: int = 10) -> list[Movie]:
        result = await self.db.execute(select(Movie).offset(skip).limit(limit))
        return result.scalars().all()

    async def update(self, movie: Movie, update_data: dict) -> Movie:
        for key, value in update_data.items():
            setattr(movie, key, value)

        await self.db.commit()
        await self.db.refresh(movie)
        return movie
