from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_model import Event, EventSection, EventShow, EventShowSeat, Screen, SeatMaster, Theater
from app.schema.event import EventCreate, EventSectionCreate, EventShowCreate


class EventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def venue_exists(self, venue_id: int) -> bool:
        venue = await self.db.scalar(select(Theater).where(Theater.id == venue_id))
        return venue is not None

    async def screen_exists(self, screen_id: int) -> bool:
        screen = await self.db.scalar(select(Screen).where(Screen.id == screen_id))
        return screen is not None

    async def create_event(self, event_data: EventCreate) -> Event:
        event = Event(
            title=event_data.title,
            performer=event_data.performer,
            event_type=event_data.event_type,
            description=event_data.description,
        )
        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)
        return event

    async def get_event_by_id(self, event_id: int) -> Event | None:
        return await self.db.scalar(select(Event).where(Event.id == event_id))

    async def list_all_events(self, skip: int = 0, limit: int = 20) -> list[Event]:
        result = await self.db.execute(select(Event).offset(skip).limit(limit))
        return result.scalars().all()

    async def update_event(self, event: Event, update_data: dict) -> Event:
        for key, value in update_data.items():
            setattr(event, key, value)

        await self.db.commit()
        await self.db.refresh(event)
        return event

    async def create_event_show(self, show_data: EventShowCreate, start_naive: datetime, end_naive: datetime) -> EventShow:
        event_show = EventShow(
            event_id=show_data.event_id,
            venue_id=show_data.venue_id,
            screen_id=show_data.screen_id,
            start_time=start_naive,
            end_time=end_naive,
            total_show_capacity=show_data.total_show_capacity,
            event_format=show_data.event_format,
            base_price=show_data.base_price,
        )
        self.db.add(event_show)
        await self.db.commit()
        await self.db.refresh(event_show)
        return event_show

    async def list_seat_masters_by_screen(self, screen_id: int) -> list[SeatMaster]:
        result = await self.db.execute(
            select(SeatMaster)
            .where(SeatMaster.screen_id == screen_id)
            .order_by(SeatMaster.row_label, SeatMaster.column_no)
        )
        return result.scalars().all()

    async def create_event_show_seats(self, event_show_id: int, seats: list[SeatMaster]) -> int:
        event_show_seats = [
            EventShowSeat(event_show_id=event_show_id, seat_master_id=seat.id)
            for seat in seats
        ]
        self.db.add_all(event_show_seats)
        await self.db.commit()
        return len(event_show_seats)

    async def get_event_show_by_id(self, event_show_id: int) -> EventShow | None:
        return await self.db.scalar(select(EventShow).where(EventShow.id == event_show_id))

    async def list_shows_by_event(self, event_id: int) -> list[EventShow]:
        result = await self.db.execute(
            select(EventShow).where(EventShow.event_id == event_id).order_by(EventShow.start_time)
        )
        return result.scalars().all()

    async def update_event_show(self, event_show: EventShow, update_data: dict) -> EventShow:
        for key, value in update_data.items():
            setattr(event_show, key, value)

        await self.db.commit()
        await self.db.refresh(event_show)
        return event_show

    async def get_event_section_by_id(self, section_id: int) -> EventSection | None:
        return await self.db.scalar(select(EventSection).where(EventSection.id == section_id))

    async def list_sections_by_event_show(self, event_show_id: int) -> list[EventSection]:
        result = await self.db.execute(
            select(EventSection).where(EventSection.event_show_id == event_show_id).order_by(EventSection.name)
        )
        return result.scalars().all()

    async def create_event_section(self, section_data: EventSectionCreate) -> EventSection:
        available_inventory = section_data.available_inventory
        if available_inventory is None:
            available_inventory = section_data.total_capacity

        section = EventSection(
            event_show_id=section_data.event_show_id,
            name=section_data.name,
            total_capacity=section_data.total_capacity,
            available_inventory=available_inventory,
            price=section_data.price,
        )
        self.db.add(section)
        await self.db.commit()
        await self.db.refresh(section)
        return section

    async def update_event_section(self, section: EventSection, update_data: dict) -> EventSection:
        for key, value in update_data.items():
            setattr(section, key, value)

        await self.db.commit()
        await self.db.refresh(section)
        return section

    async def get_total_section_capacity(self, event_show_id: int) -> int:
        result = await self.db.execute(
            select(func.coalesce(func.sum(EventSection.total_capacity), 0)).where(
                EventSection.event_show_id == event_show_id
            )
        )
        return int(result.scalar_one())

    async def get_total_event_show_seats(self, event_show_id: int) -> int:
        result = await self.db.execute(
            select(func.count(EventShowSeat.id)).where(EventShowSeat.event_show_id == event_show_id)
        )
        return int(result.scalar_one())

    async def rollback(self) -> None:
        await self.db.rollback()
