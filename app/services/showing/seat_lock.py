import redis.asyncio as redis
from fastapi import HTTPException

class SeatLockService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def lock_seat(self, show_id: int, show_seat_id: int, seat_number: str, user_id: str):
        """Seat lock logic to lock seat for 10 min for a user"""

        map_key = f"seat_map:{show_id}"
        lock_key = f"seat_lock:{show_id}:{show_seat_id}"

        current_status = await self.redis.json().get(map_key, f"$.{seat_number}.status")

        if current_status and current_status[0] == "booked":
            raise HTTPException(
                status_code=400,
                detail="This seat is already permanently booked."
            )


        is_locked = await self.redis.set(lock_key, user_id, ex=600, nx=True)

        if not is_locked:
            current_owner = await self.redis.get(lock_key)
            if current_owner == user_id:
                return {"status": "success", "message": "Lock already held"}

            raise HTTPException(
                status_code=409,
                detail="Seat is currently being held by another user"
            )


        await self.redis.json().set(map_key, f"$.{seat_number}.status", "locked")

        return {"status": "success", "message": "Seat reserved for 10 minutes"}
