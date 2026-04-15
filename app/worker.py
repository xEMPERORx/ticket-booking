
import asyncio

async def monitor_seat_locks(redis):
    # Optional: Enable notifications automatically on start
    await redis.config_set("notify-keyspace-events", "Ex")

    pubsub = redis.pubsub()
    await pubsub.psubscribe("__keyevent@0__:expired")
    print("Worker started: Listening for expired seat locks...")

    try:
        async for message in pubsub.listen():
            if message["type"] == "pmessage":
                expired_key = message["data"]

                if expired_key.startswith("seat_lock:"):
                    try:
                        _, show_id, seat_id = expired_key.split(":")
                        map_key = f"seat_map:{show_id}"
                        # Ensure path handles string vs int IDs correctly
                        path = f"$..[?(@.id=={seat_id})]"

                        # Fetch data (always returns a list for JSONPath)
                        matches = await redis.json().get(map_key, path)

                        if matches and isinstance(matches, list):
                            current_status = matches[0].get("status")
                            if current_status == "locked":
                                await redis.json().set(map_key, f"{path}.status", "available")
                                print(f"Reset: Seat {seat_id} is now available.")
                            else:
                                print(f"Ignored: Seat {seat_id} status is {current_status}.")
                    except Exception as e:
                        print(f"Error: {e}")
    except asyncio.CancelledError:
        pass
