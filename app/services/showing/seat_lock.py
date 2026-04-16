import redis.asyncio as redis
from fastapi import HTTPException

LUA_LOCK_SEATS = """
local map_key = KEYS[1]
local user_id = ARGV[1]
local lock_timeout = ARGV[2]
local show_id = map_key:match(":(%d+)$")
local seat_info = {}

for i = 3, #ARGV do
    local s_num = ARGV[i]
    local seat_data = redis.call("JSON.GET", map_key, "$." .. s_num)

    if not seat_data or seat_data == "[]" then
        return redis.error_reply("Seat " .. s_num .. " not found")
    end

    local decoded = cjson.decode(seat_data)[1]
    if decoded.status == "booked" or decoded.status == "locked" then
        return redis.error_reply("Seat " .. s_num .. " is unavailable")
    end

    table.insert(seat_info, {num = s_num, id = decoded.id})
end

for _, seat in ipairs(seat_info) do
    local lock_key = "seat_lock:" .. show_id .. ":" .. seat.id
    redis.call("SET", lock_key, user_id, "EX", lock_timeout, "NX")
    redis.call("JSON.SET", map_key, "$." .. seat.num .. ".status", '"locked"')
end

return "OK"
"""


class SeatLockService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def lock_seat(self, show_id: int, seat_numbers: list[str], user_id: str):
        map_key = f"seat_map:{show_id}"

        script = self.redis.register_script(LUA_LOCK_SEATS)

        try:

            result = await script(keys=[map_key], args=[user_id, 30, *seat_numbers])

            if isinstance(result, dict) and "err" in result:
                raise HTTPException(409, result["err"])

            return {"status": "success", "message": "Seats locked atomically"}

        except Exception as e:
            raise HTTPException(500, str(e))
