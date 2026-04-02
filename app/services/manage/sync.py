import redis.asyncio as redis
from app.repositories.manage.sync import SyncRepository

class SyncService:
    def __init__(self, repo: SyncRepository, redis_client: redis.Redis):
        self.repo = repo
        self.redis = redis_client

    async def initialize_show_inventory(self, show_id: int, screen_id: int):
        """Add the physical seat to the show seat table and make the map of this show """
        physical_seats = await self.repo.get_physical_seats(screen_id)

        if not physical_seats:
            return {"status": "error", "message": "No physical seats found for this screen"}

        seat_ids = [seat.id for seat in physical_seats]
        seats_initialized = await self.repo.create_show_seats(show_id, seat_ids)
        rows = await self.repo.get_show_seat_rows(show_id)


        map_key = f"seat_map:{show_id}"

        map = {
                row.seat_number: {
                    "id": row.id,
                    "status": "booked" if row.is_reserved else "available"
                }
                for row in rows
            }

        await self.redis.json().set(map_key, "$", map)
        return {"status": "success", "seats_initialized": seats_initialized}
