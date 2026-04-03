import redis.asyncio as redis
from fastapi import HTTPException

from app.repositories.showing.event_show_seat import EventShowSeatRepository


class EventSeatService:
    def __init__(self, repo: EventShowSeatRepository, redis_client: redis.Redis):
        self.repo = repo
        self.redis = redis_client
 
    async def get_seating_map(self, event_show_id: int):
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

        updates_made = False
        for seat_no, data in seat_data.items():
            if data["status"] == "locked":
                lock_exists = await self.redis.exists(f"event_seat_lock:{event_show_id}:{data['id']}")
                if not lock_exists:
                    seat_data[seat_no]["status"] = "available"
                    updates_made = True

        if updates_made:
            await self.redis.json().set(map_key, "$", seat_data)

        return seat_data



    async def get_seat_details(self, event_show_id: int, seat_no: str):
        map_key = f"event_seat_map:{event_show_id}"
        seat_data = await self.redis.json().get(map_key, f"$.{seat_no}")

        if not seat_data:
            raise HTTPException(status_code=404, detail="Seat not found in this event show")

        return {"seat_no": seat_no, "status": seat_data[0]["status"]}



    async def lock_seat(self, event_show_id: int, seat_number: str, user_id: str):
        map_key = f"event_seat_map:{event_show_id}"

        seat_data = await self.redis.json().get(map_key, f"$.{seat_number}")

        if not seat_data:
            raise HTTPException(status_code=404, detail="Seat not found")

        event_show_seat_id = seat_data[0]["id"]
        current_status = seat_data[0]["status"]

        if current_status == "booked":
            raise HTTPException(status_code=409, detail="Seat already booked")

        lock_key = f"event_seat_lock:{event_show_id}:{event_show_seat_id}"

        is_locked = await self.redis.set(lock_key, user_id, ex=600, nx=True)
        if not is_locked:
            raise HTTPException(status_code=409, detail="Seat is currently unavailable")

        try:
            await self.redis.json().set(map_key, f"$.{seat_number}.status", "locked")
            return {"status": "success", "message": "Seat reserved"}
        except Exception as exc:
            await self.redis.delete(lock_key)
            await self.redis.json().set(map_key, f"$.{seat_number}.status", "available")
            raise HTTPException(status_code=500, detail=f"Internal error: {str(exc)}")
