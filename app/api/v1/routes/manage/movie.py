from fastapi import APIRouter, Depends, status
from typing import Annotated, List
from app.core.dependency_factory import get_movie_service
from app.schema.manage import MovieCreate, MovieOut, MovieUpdate
from app.services.manage.movie import MovieService

router = APIRouter(tags=["Movies"])

@router.post("/", response_model=MovieOut, status_code=status.HTTP_201_CREATED)
async def create_new_movie(
    movie: MovieCreate,
    movie_service: Annotated[MovieService, Depends(get_movie_service)]
):

    return await movie_service.create_movie(movie)


@router.get("/{movie_id}", response_model=MovieOut)
async def read_movie(
    movie_id: int,
    movie_service: Annotated[MovieService, Depends(get_movie_service)]
):
    return await movie_service.get_movie_by_id(movie_id)


@router.get("/", response_model=List[MovieOut])
async def read_all_movies(
    movie_service: Annotated[MovieService, Depends(get_movie_service)],
    skip: int = 0,
    limit: int = 10
):
    return await movie_service.list_all_movies(skip=skip, limit=limit)


@router.patch("/{movie_id}", response_model=MovieOut)
async def patch_movie(
    movie_id: int,
    movie_update: MovieUpdate,
    movie_service: Annotated[MovieService, Depends(get_movie_service)]
):

    return await movie_service.patch_movie_by_id(movie_id, movie_update)
