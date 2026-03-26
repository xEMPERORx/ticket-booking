from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import UUID, update, and_
from fastapi import HTTPException
from app.models.db_model import Booking, ShowSeat, BookingStatus
import redis.asyncio as redis

class BookingService:
    def __init__(self, db: AsyncSession, redis_client: redis.Redis):
        self.db = db
        self.redis = redis_client

    async def finalize_booking(self, user_id: UUID, show_id: int, show_seat_id: int, seat_number: str):
        """Finalize the movie booking of the locked seat"""

        lock_key = f"seat_lock:{show_id}:{show_seat_id}"
        map_key = f"seat_map:{show_id}"

        current_holder = await self.redis.get(lock_key)

        if not current_holder or current_holder != str(user_id):
            raise HTTPException(
                status_code=403,
                detail="Seat lock expired or you do not own this reservation"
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
                raise HTTPException(status_code=400, detail="Seat already booked by another user")

            new_booking = Booking(
                user_id=user_id,
                show_id=show_id,
                seat_id=show_seat_id,
                status=BookingStatus.CONFIRMED
            )
            self.db.add(new_booking)


            await self.redis.json().set(map_key, f"$.{seat_number}.status", "booked")

            await self.db.commit()
            await self.db.refresh(new_booking)
            await self.redis.delete(lock_key)

            return new_booking

        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Booking failed: {str(e)}")
