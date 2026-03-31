from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.esclient import es_client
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

        try:
            movie_doc = {
                "id": new_movie.id,
                "type": "movie",
                "name": new_movie.title,
                "genre": new_movie.genre,
                "rating": new_movie.rating,
                "language": new_movie.language,
                "created_at": new_movie.created_at.isoformat() if hasattr(new_movie, 'created_at') else None
            }

            await es_client.index(
                index="search_index",
                id=f"movie_{new_movie.id}",
                document=movie_doc,
                refresh=True
            )

        except Exception as e:

            print(f"Failed to index movie in Elasticsearch: {e}")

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
