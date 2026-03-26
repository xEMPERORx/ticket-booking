import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.db_model import SeatMaster, ShowSeat

class SyncService:
    def __init__(self, db: AsyncSession, redis_client: redis.Redis):
        self.db = db
        self.redis = redis_client

    async def initialize_show_inventory(self, show_id: int, screen_id: int):
        """Add the physical seat to the show seat table and make the map of this show """
        physical_seats = await self.db.scalars(
            select(SeatMaster).where(SeatMaster.screen_id == screen_id)
        )

        if not physical_seats:
            return {"status": "error", "message": "No physical seats found for this screen"}

        postgres_show_seats = []
        redis_payload = {}

        for seat in physical_seats:
            postgres_show_seats.append(
                ShowSeat(
                    show_id=show_id,
                    seat_master_id=seat.id,
                    is_reserved=False,
                    version=1
                )
            )
            redis_payload[seat.seat_number] = "available"

        self.db.add_all(postgres_show_seats)
        await self.db.commit()

        query = (
                select(SeatMaster.seat_number, ShowSeat.id, ShowSeat.is_reserved)
                .join(ShowSeat, ShowSeat.seat_master_id == SeatMaster.id)
                .where(ShowSeat.show_id == show_id)
            )
        result = await self.db.execute(query)
        rows = result.all()


        map_key = f"seat_map:{show_id}"

        map = {
                row.seat_number: {
                    "id": row.id,
                    "status": "booked" if row.is_reserved else "available"
                }
                for row in rows
            }

        await self.redis.json().set(map_key, "$", map)
        return {"status": "success", "seats_initialized": len(postgres_show_seats)}
