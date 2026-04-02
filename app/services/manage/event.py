from fastapi import HTTPException
from app.models.db_model import EventFormat
from app.repositories.manage.event import EventRepository
from app.schema.event import EventCreate, EventSectionCreate, EventSectionUpdate, EventShowCreate, EventShowUpdate, EventUpdate


class EventService:
    def __init__(self, repo: EventRepository):
        self.repo = repo

    async def create_event(self, event_data: EventCreate):
        return await self.repo.create_event(event_data)

    async def get_event_by_id(self, event_id: int):
        event = await self.repo.get_event_by_id(event_id)
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        return event

    async def list_all_events(self, skip: int = 0, limit: int = 20):
        return await self.repo.list_all_events(skip=skip, limit=limit)

    async def update_event(self, event_id: int, event_data: EventUpdate):
        event = await self.get_event_by_id(event_id)
        update_data = event_data.model_dump(exclude_unset=True)
        return await self.repo.update_event(event, update_data)

    async def get_event_show_by_id(self, event_show_id: int):
        event_show = await self.repo.get_event_show_by_id(event_show_id)
        if not event_show:
            raise HTTPException(status_code=404, detail="Event show not found")
        return event_show

    async def list_shows_by_event(self, event_id: int):
        event = await self.get_event_by_id(event_id)
        if not event:
            raise HTTPException(status_code=404,detail="Event not found")
        return await self.repo.list_shows_by_event(event_id)

    async def create_event_show(self, show_data: EventShowCreate):

        venue_exists = await self.repo.venue_exists(show_data.venue_id)
        if not venue_exists:
            raise HTTPException(status_code=404, detail="Venue not found")

        if show_data.event_format == EventFormat.SEATED:
            if not show_data.screen_id:
                raise HTTPException(status_code=400, detail="screen_id is required for seated events")

            screen_exists = await self.repo.screen_exists(show_data.screen_id)
            if not screen_exists:
                raise HTTPException(status_code=404, detail="Screen not found")

            if show_data.base_price is None:
                raise HTTPException(status_code=400, detail="base_price is required for seated events")

        start_naive = show_data.start_time.replace(tzinfo=None)
        end_naive = show_data.end_time.replace(tzinfo=None)

        try:
            event_show = await self.repo.create_event_show(show_data, start_naive, end_naive)

            if show_data.event_format == EventFormat.SEATED and show_data.screen_id:
                seats = await self.repo.list_seat_masters_by_screen(show_data.screen_id)
                if not seats:
                    raise HTTPException(status_code=404, detail="No seats found for the screen")

                if len(seats) != show_data.total_show_capacity:
                    raise HTTPException(
                        status_code=400,
                        detail="Event capacity must match the number of seats for seated events",
                    )

                await self.repo.create_event_show_seats(event_show.id, seats)

            return event_show

        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to create event show: {str(exc)}")



    async def update_event_show(self, event_show_id: int, show_data: EventShowUpdate):
        event_show = await self.get_event_show_by_id(event_show_id)
        update_data = show_data.model_dump(exclude_unset=True)
        return await self.repo.update_event_show(event_show, update_data)


    async def create_event_section(self, section_data: EventSectionCreate):
        event_show = await self.get_event_show_by_id(section_data.event_show_id)

        if event_show.event_format != EventFormat.GENERAL_ADMISSION:
            raise HTTPException(status_code=400, detail="Sections are only allowed for general admission events")

        existing_capacity = await self.repo.get_total_section_capacity(section_data.event_show_id)
        if existing_capacity + section_data.total_capacity > event_show.total_show_capacity:
            raise HTTPException(status_code=400, detail="Section capacity exceeds event show capacity")

        return await self.repo.create_event_section(section_data)


    async def list_sections_by_event_show(self, event_show_id: int):
        await self.get_event_show_by_id(event_show_id)
        return await self.repo.list_sections_by_event_show(event_show_id)


    async def update_event_section(self, section_id: int, section_data: EventSectionUpdate):
        section = await self.repo.get_event_section_by_id(section_id)
        if not section:
            raise HTTPException(status_code=404, detail="Event section not found")

        event_show = await self.get_event_show_by_id(section.event_show_id)
        if event_show.event_format != EventFormat.GENERAL_ADMISSION:
            raise HTTPException(status_code=400, detail="Sections are only allowed for general admission events")

        update_data = section_data.model_dump(exclude_unset=True)
        return await self.repo.update_event_section(section, update_data)
