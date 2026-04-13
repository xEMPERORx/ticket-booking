from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependency_factory import get_search_service
from app.schema.search import SearchResponse
from app.services.search.service import SearchService


router = APIRouter(tags=["Search"])

@router.get("/search", response_model=SearchResponse)
async def general_search(
    search_service: Annotated[SearchService, Depends(get_search_service)],
    q: Annotated[str, Query(min_length=2)],
    resource_type: Annotated[str,Query(alias="type")]=None,
    page: Annotated[int ,Query(ge=1)]=1,
    limit: Annotated[int,Query(ge=1, le=100)]=10,
):
    return await search_service.search(
        query_text=q,
        resource_type=resource_type,
        page=page,
        limit=limit,
    )
