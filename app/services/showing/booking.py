from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import UUID, select, update, and_
from fastapi import HTTPException
from app.models.db_model import Booking, Movie, Show, ShowSeat, BookingStatus, Theater, User
import redis.asyncio as redis
from app.services.ticket_mail import send_booking_mail
class BookingService:
    def __init__(self, db: AsyncSession, redis_client: redis.Redis):
        self.db = db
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
            stmt = (
                update(ShowSeat)
                .where(
                    and_(
                        ShowSeat.id == show_seat_id,
                        ShowSeat.is_reserved == False
                    )
                )
                .values(is_reserved=True)
                .returning(ShowSeat.id)
            )

            result = await self.db.execute(stmt)
            updated_id = result.scalar_one_or_none()

            if not updated_id:
                raise HTTPException(status_code=400, detail="Seat is already booked ")

            new_booking = Booking(
                user_id=user_id,
                show_id=show_id,
                seat_id=show_seat_id,
                status=BookingStatus.CONFIRMED
            )
            self.db.add(new_booking)

            user_res = await self.db.execute(select(User.email).where(User.id == user_id))
            user_email = user_res.scalar()

            show_query = (
                select(Show.start_time, Show.base_price, Movie.title)
                .join(Movie, Movie.id == Show.movie_id)
                .where(Show.id == show_id)
            )
            show_res = await self.db.execute(show_query)
            start_time, price, movie_title = show_res.fetchone()

            await self.redis.json().set(map_key, f"$.{seat_number}.status", "booked")
            await self.redis.delete(lock_key)

            await self.db.commit()
            await self.db.refresh(new_booking)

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
            await self.db.rollback()
            raise HTTPException(status_code=500, detail="Booking failed")
