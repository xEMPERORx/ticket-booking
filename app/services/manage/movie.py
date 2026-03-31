from fastapi import HTTPException
from app.core.esclient import es_client
from app.models.db_model import Movie
from app.repositories.manage.movie import MovieRepository
from app.schema.manage import MovieCreate, MovieUpdate


class MovieService:
    def __init__(self, repo: MovieRepository):
        self.repo = repo

    async def create_movie(self, movie_data: MovieCreate) -> Movie:
        """Business logic for adding a movie record"""
        new_movie = await self.repo.create(movie_data)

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
        result = await self.repo.get_by_id(movie_id)
        if not result:
            raise HTTPException(status_code=404, detail="Movie not found")

        return result


    async def list_all_movies(self, skip: int = 0, limit: int = 10):
        """Logic for movie listing"""
        return await self.repo.list_all(skip=skip, limit=limit)


    async def patch_movie_by_id(self, movie_id: int, movie_data: MovieUpdate) -> Movie | None:
        """Business logic for patching a single movie"""
        movie = await self.repo.get_by_id(movie_id)
        if not movie:
            raise HTTPException(status_code=404, detail="Movie not found")

        update_data = movie_data.model_dump(exclude_unset=True)
        return await self.repo.update(movie, update_data)
