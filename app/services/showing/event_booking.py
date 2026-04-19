from datetime import datetime

import redis.asyncio as redis
from fastapi import HTTPException

from app.models.db_model import EventFormat
from app.repositories.showing.event_booking import EventBookingRepository
from app.schema.event import EventSeatBookingCreate, EventSectionBookingCreate
from app.services.ticket_mail import send_event_seated_mail, send_event_section_mail
from app.services.showing.pricing import calculate_total_amount


class EventBookingService:
    def __init__(self, repo: EventBookingRepository, redis_client: redis.Redis):
        self.repo = repo
        self.redis = redis_client

    async def _ensure_event_seat_map(self, event_show_id: int):
        map_key = f"event_seat_map:{event_show_id}"
        seat_data = await self.redis.json().get(map_key)

        if not seat_data:
            rows = await self.repo.get_event_show_seat_rows(event_show_id)
            if not rows:
                raise HTTPException(status_code=404, detail="No seats found")

            rebuild_map = {
                row.seat_number: {
                    "id": row.id,
                    "status": "booked" if row.is_reserved else "available",
                }
                for row in rows
            }
            await self.redis.json().set(map_key, "$", rebuild_map)
            return rebuild_map

        return seat_data

    async def finalize_section_booking(
        self,
        user_id,
        booking_data: EventSectionBookingCreate,
    ):
        event_show = await self.repo.get_event_show(booking_data.event_show_id)
        if not event_show:
            raise HTTPException(status_code=404, detail="Event show not found")

        if event_show.event_format != EventFormat.STANDING:
            raise HTTPException(status_code=400, detail="This event does not use section-based booking")

        section = await self.repo.get_section_payload(booking_data.section_id)
        if not section or section.event_show_id != booking_data.event_show_id:
            raise HTTPException(status_code=404, detail="Event section not found")

        reserved_id = await self.repo.reserve_section_inventory(booking_data.section_id, booking_data.quantity)
        if not reserved_id:
            raise HTTPException(status_code=400, detail="Section inventory is not sufficient")

        start_time, end_time, base_price, event_title, venue_name, event_type, event_format = await self.repo.get_event_show_payload(
            booking_data.event_show_id
        )
        total_amount = calculate_total_amount(section.price, booking_data.quantity)

        try:
            booking = await self.repo.create_section_booking(
                user_id=user_id,
                event_show_id=booking_data.event_show_id,
                section_id=booking_data.section_id,
                quantity=booking_data.quantity,
                total_amount=total_amount,
            )

            user_email = await self.repo.get_user_email(user_id)

            await self.repo.commit()
            await self.repo.refresh_booking(booking)

            formatted_time = start_time.strftime("%A, %d %b at %I:%M %p")
            send_event_section_mail(
                email=user_email,
                booking_id=booking.id,
                event_title=event_title,
                venue_name=venue_name,
                show_time=formatted_time,
                section_name=f"Section {section.name}",
                quantity=booking_data.quantity,
                price=float(total_amount),
            )

            return booking

        except Exception:
            await self.repo.rollback()
            raise HTTPException(status_code=500, detail="Event booking failed")

    async def finalize_seated_booking(
        self,
        user_id,
        booking_data: EventSeatBookingCreate,
    ):
        event_show = await self.repo.get_event_show(booking_data.event_show_id)
        if not event_show:
            raise HTTPException(status_code=404, detail="Event show not found")

        if event_show.event_format != EventFormat.SEATED:
            raise HTTPException(status_code=400, detail="This event does not use seat-based booking")

        seat_map = await self._ensure_event_seat_map(booking_data.event_show_id)
        if not seat_map:
            raise HTTPException(status_code=404, detail="Seat map not found")

        locked_seat_ids: list[int] = []
        seat_lock_keys: list[str] = []

        for seat_number in booking_data.seat_numbers:
            seat_data = await self.redis.json().get(
                f"event_seat_map:{booking_data.event_show_id}",
                f"$.{seat_number}",
            )
            if not seat_data:
                raise HTTPException(status_code=404, detail=f"Seat {seat_number} not found")

            seat_info = seat_data[0]
            event_show_seat_id = seat_info["id"]
            lock_key = f"event_seat_lock:{booking_data.event_show_id}:{event_show_seat_id}"
            current_holder = await self.redis.get(lock_key)

            if not current_holder or current_holder != str(user_id):
                raise HTTPException(status_code=403, detail="Seat lock expired")

            updated_id = await self.repo.reserve_event_show_seat(event_show_seat_id)
            if not updated_id:
                raise HTTPException(status_code=400, detail=f"Seat {seat_number} is already booked")

            locked_seat_ids.append(event_show_seat_id)
            seat_lock_keys.append(lock_key)

        start_time,base_price, event_title, venue_name = await self.repo.get_event_show_payload(
            booking_data.event_show_id
        )
        if base_price is None:
            raise HTTPException(status_code=400, detail="base_price is required for seated event booking")

        total_amount = calculate_total_amount(base_price, len(booking_data.seat_numbers))

        try:
            booking = await self.repo.create_seated_booking(
                user_id=user_id,
                event_show_id=booking_data.event_show_id,
                quantity=len(booking_data.seat_numbers),
                total_amount=total_amount,
            )
            await self.repo.add_booking_seats(booking.id, locked_seat_ids)

            user_email = await self.repo.get_user_email(user_id)

            await self.repo.commit()
            await self.repo.refresh_booking(booking)

            map_key = f"event_seat_map:{booking_data.event_show_id}"
            for seat_number, lock_key in zip(booking_data.seat_numbers, seat_lock_keys):
                await self.redis.json().set(map_key, f"$.{seat_number}.status", "booked")
                await self.redis.delete(lock_key)

            formatted_time = start_time.strftime("%A, %d %b at %I:%M %p")
            send_event_seated_mail(
                email=user_email,
                booking_id=booking.id,
                event_title=event_title,
                venue_name=venue_name,
                show_time=formatted_time,
                seat_numbers=", ".join(booking_data.seat_numbers),
                price=float(total_amount),
            )

            return booking

        except Exception:
            await self.repo.rollback()
            raise HTTPException(status_code=500, detail="Event booking failed")
