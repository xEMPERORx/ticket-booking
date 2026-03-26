from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, List

from app.core.dependencies import permission_required
from app.database.db import get_db
from app.schema.manage import MovieCreate, MovieOut
from app.services.manage.movie import MovieService

router = APIRouter(tags=["Movies"])

@router.post("/", response_model=MovieOut, status_code=status.HTTP_201_CREATED)
async def create_new_movie(
    movie: MovieCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):

    return await MovieService(db).create_movie(movie)


@router.get("/{movie_id}", response_model=MovieOut)
async def read_movie(
    movie_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await MovieService(db).get_movie_by_id(movie_id)


@router.get("/", response_model=List[MovieOut])
async def read_all_movies(
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = 0,
    limit: int = 10
):
    return await MovieService(db).list_all_movies(skip=skip, limit=limit)


@router.patch("/{movie_id}", response_model=MovieOut)
async def read_movie(
    movie_id: int,
    db: Annotated[AsyncSession, Depends(get_db)]
):

    return await MovieService(db).patch_movie_by_id(movie_id)
