from sqlalchemy import UUID
from fastapi import HTTPException
import redis.asyncio as redis
from app.repositories.showing.booking import BookingRepository
from app.services.ticket_mail import send_booking_mail


class BookingService:
    def __init__(self, repo: BookingRepository, redis_client: redis.Redis):
        self.repo = repo
        self.redis = redis_client

    async def finalize_booking(self, user_id: UUID, show_id: int, seat_number: str):
        """Finalize the movie booking of the locked seat using seat_number lookup"""

        map_key = f"seat_map:{show_id}"

        seat_data = await self.redis.json().get(map_key, f"$.{seat_number}")
        if not seat_data:
            raise HTTPException(status_code=404, detail="Seat definition not found")

        seat_info = seat_data[0]
        show_seat_id = seat_info["id"]

        lock_key = f"seat_lock:{show_id}:{show_seat_id}"
        current_holder = await self.redis.get(lock_key)

        if not current_holder or current_holder != str(user_id):
            raise HTTPException(
                status_code=403,
                detail="Seat lock expired"
            )

        try:
            updated_id = await self.repo.reserve_show_seat(show_seat_id)

            if not updated_id:
                raise HTTPException(status_code=400, detail="Seat is already booked ")

            new_booking = await self.repo.create_booking(user_id, show_id, show_seat_id)

            user_email = await self.repo.get_user_email(user_id)

            show_payload = await self.repo.get_show_mail_payload(show_id)
            start_time, price, movie_title = show_payload

            await self.redis.json().set(map_key, f"$.{seat_number}.status", "booked")
            await self.redis.delete(lock_key)

            await self.repo.commit()
            await self.repo.refresh_booking(new_booking)

            formatted_time = start_time.strftime("%A, %d %b at %I:%M %p")
            send_booking_mail(
                email=user_email,
                booking_id=new_booking.id,
                movie_title=movie_title,
                show_time=formatted_time,
                seat_number=seat_number,
                price=float(price)
            )

            return new_booking

        except Exception as e:
            await self.repo.rollback()
            raise HTTPException(status_code=500, detail="Booking failed")
