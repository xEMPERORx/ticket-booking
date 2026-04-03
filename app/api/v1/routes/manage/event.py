from typing import Annotated, List
from fastapi import APIRouter, Depends, status
from app.core.dependency_factory import get_event_service
from app.schema.event import EventCreate, EventOut, EventSectionCreate, EventSectionOut, EventSectionUpdate, EventShowCreate, EventShowOut, EventShowUpdate, EventUpdate
from app.services.manage.event import EventService


router = APIRouter(tags=["Events"])


@router.post("/", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_new_event(
    event: EventCreate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.create_event(event)


@router.get("/{event_id}", response_model=EventOut)
async def read_event(
    event_id: int,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.get_event_by_id(event_id)


@router.get("/", response_model=List[EventOut])
async def read_all_events(
    event_service: Annotated[EventService, Depends(get_event_service)],
    skip: int = 0,
    limit: int = 20,
):
    return await event_service.list_all_events(skip=skip, limit=limit)


@router.patch("/{event_id}", response_model=EventOut)
async def patch_event(
    event_id: int,
    event_update: EventUpdate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.update_event(event_id, event_update)



@router.post("/shows", response_model=EventShowOut, status_code=status.HTTP_201_CREATED)
async def create_new_event_show(
    show: EventShowCreate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.create_event_show(show)



@router.get("/shows/{event_show_id}", response_model=EventShowOut)
async def read_event_show(
    event_show_id: int,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.get_event_show_by_id(event_show_id)


@router.get("/{event_id}/shows", response_model=List[EventShowOut])
async def read_event_shows(
    event_id: int,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.list_shows_by_event(event_id)


@router.patch("/shows/{event_show_id}", response_model=EventShowOut)
async def patch_event_show(
    event_show_id: int,
    show_update: EventShowUpdate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.update_event_show(event_show_id, show_update)


@router.post("/sections", response_model=EventSectionOut, status_code=status.HTTP_201_CREATED)
async def create_event_section(
    section: EventSectionCreate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.create_event_section(section)


@router.get("/shows/{event_show_id}/sections", response_model=List[EventSectionOut])
async def read_event_sections(
    event_show_id: int,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.list_sections_by_event_show(event_show_id)


@router.patch("/sections/{section_id}", response_model=EventSectionOut)
async def patch_event_section(
    section_id: int,
    section_update: EventSectionUpdate,
    event_service: Annotated[EventService, Depends(get_event_service)],
):
    return await event_service.update_event_section(section_id, section_update)
