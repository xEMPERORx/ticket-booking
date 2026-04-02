import redis.asyncio as redis
from fastapi import HTTPException

class SeatLockService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def lock_seat(self, show_id: int, seat_number: str, user_id: str):
        map_key = f"seat_map:{show_id}"

        seat_data = await self.redis.json().get(map_key, f"$.{seat_number}")
        if not seat_data:
            raise HTTPException(status_code=404, detail="Seat not found")

        show_seat_id = seat_data[0]["id"]
        current_status = seat_data[0]["status"]

        if current_status == "booked":
            raise HTTPException(status_code=409, detail="Seat already booked")

        lock_key = f"seat_lock:{show_id}:{show_seat_id}"

        is_locked = await self.redis.set(lock_key, user_id, ex=600, nx=True)
        if not is_locked:
            raise HTTPException(status_code=409, detail="Seat is currently unavailable")

        try:
            await self.redis.json().set(map_key, f"$.{seat_number}.status", "locked")
            return {"status": "success", "message": "Seat reserved"}

        except Exception as e:
            await self.redis.delete(lock_key)
            await self.redis.json().set(map_key, f"$.{seat_number}.status", "available")
            raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")
