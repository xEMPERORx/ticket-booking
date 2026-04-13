import redis.asyncio as redis
from fastapi import HTTPException

class SeatLockService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def lock_seat(self, show_id: int, seat_number: list[str], user_id: str):
        map_key = f"seat_map:{show_id}"
        async with self.redis.pipeline() as pipe:
            for s in seat_number:
                # Explicitly fetch only the fields we need
                pipe.json().get(map_key, f"$.{s}.status", f"$.{s}.id")
            raw_results = await pipe.execute()
        lock_keys = []
        try:
            for s_num, result in zip(seat_number, raw_results):

                status_list = result.get(f"$.{s_num}.status")
                id_list = result.get(f"$.{s_num}.id")

                if not status_list or not id_list:
                    raise HTTPException(404, f"Seat {s_num} not found")

                if status_list[0] == "booked":
                    raise HTTPException(409, f"Seat {s_num} is already booked")

                lock_keys.append(f"seat_lock:{show_id}:{id_list[0]}")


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
