import redis.asyncio as redis
from fastapi import HTTPException

class SeatLockService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def lock_seat(self, show_id: int, seat_number: list[str], user_id: str):
        map_key = f"seat_map:{show_id}"
        paths = [f"$.{s}" for s in seat_number]
        all_data = await self.redis.json().get(map_key, *paths)

        lock_keys = []
        try:
            for s_num in seat_number:
                seat_list = all_data.get(f"$.{s_num}")
                if not seat_list: raise HTTPException(404, f"{s_num} not found")

                seat = seat_list[0]
                if seat["status"] == "booked": raise HTTPException(409, f"{s_num} booked")

                lock_keys.append(f"seat_lock:{show_id}:{seat['id']}")


            async with self.redis.pipeline(transaction=True) as pipe:
                for l_key in lock_keys:
                    pipe.set(l_key, user_id, ex=600, nx=True)
                lock_results = await pipe.execute()


            if not all(lock_results):
                successful_locks = [lock_keys[i] for i, res in enumerate(lock_results) if res]
                if successful_locks:
                    await self.redis.delete(*successful_locks)
                raise HTTPException(409, "One or more seats are already being held")


            async with self.redis.pipeline() as pipe:
                for s_num in seat_number:
                    pipe.json().set(map_key, f"$.{s_num}.status", "locked")
                await pipe.execute()

            return {
                "status": "success",
                "data": {
                    "show_id": show_id,
                    "expires_in_seconds": 600,
                    "user_id": user_id
                },
                "message": f"Successfully reserved {len(seat_number)} seats for 10 minutes."
            }

        except Exception as e:
            if lock_keys:
                await self.redis.delete(*lock_keys)
            raise HTTPException(
                status_code=500,
                detail={"status": "error", "message": "Failed to update seat status", "error": str(e)}
            )
