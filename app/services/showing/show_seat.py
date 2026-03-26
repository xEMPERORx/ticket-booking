import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from app.models.db_model import ShowSeat, SeatMaster

class ShowSeatService:
    def __init__(self, db: AsyncSession, redis_client: redis.Redis):
        self.db = db
        self.redis = redis_client

    async def get_seating_map(self, show_id: int):
        """Fetch the screen map"""
        map_key = f"seat_map:{show_id}"

        seat_data = await self.redis.json().get(map_key)

        if not seat_data:

            query = (
                select(SeatMaster.seat_number, ShowSeat.id, ShowSeat.is_reserved)
                .join(ShowSeat, ShowSeat.seat_master_id == SeatMaster.id)
                .where(ShowSeat.show_id == show_id)
            )
            result = await self.db.execute(query)
            rows = result.all()

            if not rows:
                raise HTTPException(status_code=404, detail="No seats found")

            rebuild_map = {
                row.seat_number: {
                    "id": row.id,
                    "status": "booked" if row.is_reserved else "available"
                }
                for row in rows
            }
            await self.redis.json().set(map_key, "$", rebuild_map)
            return rebuild_map

        updates_made = False
        for seat_no, data in seat_data.items():
            if data["status"] == "locked":
                lock_exists = await self.redis.exists(f"seat_lock:{show_id}:{data['id']}")

                if not lock_exists:
                    seat_data[seat_no]["status"] = "available"
                    updates_made = True


        if updates_made:
            await self.redis.json().set(map_key, "$", seat_data)

        return seat_data


    async def get_seat_details(self, show_id: int, seat_no: str):
        """Checks the specific status of one seat"""
        map_key = f"seat_map:{show_id}"
        status = await self.redis.hget(map_key, seat_no)

        if not status:
            raise HTTPException(status_code=404, detail="Seat not found in this show")

        return {"seat_no": seat_no, "status": status}
