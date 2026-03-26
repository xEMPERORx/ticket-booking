from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.db_model import Movie
from app.schema.manage import MovieCreate

class MovieService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_movie(self, movie_data: MovieCreate) -> Movie:
        """Business logic for adding a movie record"""
        new_movie = Movie(
            title=movie_data.title,
            duration_mins=movie_data.duration_mins,
            language=movie_data.language,
            genre=movie_data.genre,
            rating=movie_data.rating
        )
        self.db.add(new_movie)
        await self.db.commit()
        await self.db.refresh(new_movie)
        return new_movie


    async def get_movie_by_id(self, movie_id: int) -> Movie | None:
        """Business logic for fetching a single movie"""
        result = await self.db.scalar(
            select(Movie).where(Movie.id == movie_id)
        )
        if not result:
            raise HTTPException(status_code=404, detail="Movie not found")

        return result


    async def list_all_movies(self, skip: int = 0, limit: int = 10):
        """Logic for movie listing"""
        result = await self.db.execute(
            select(Movie).offset(skip).limit(limit)
        )
        return result.scalars().all()


    async def patch_movie_by_id(self, movie_id: int) -> Movie | None:
        """Business logic for patching a single movie"""
        movie = await self.db.scalar(select(Movie).where(Movie.id == movie_id))
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        for key,value in movie.items():
            setattr(movie,key,value)
        self.db.commit()
        self.db.refresh(movie)
        return movie
