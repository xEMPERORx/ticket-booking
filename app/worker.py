import asyncio
import redis.asyncio as redis

async def monitor_seat_locks(redis_client: redis.Redis):
    """
    Listens for expired seat locks and resets the status in the seat map.
    """
    # 1. Enable Keyspace Events for Expiration (Ex)
    # This ensures Redis sends a message when a key with a TTL expires.
    await redis_client.config_set("notify-keyspace-events", "Ex")

    # 2. Create a dedicated PubSub object
    # We use this ONLY for listening.
    pubsub = redis_client.pubsub()

    # 3. Subscribe to expiration events on DB 0
    # Change '0' to your specific DB number if you aren't using the default.
    await pubsub.psubscribe("__keyevent@0__:expired")
    print("🚀 Worker started: Listening for expired seat locks...")

    try:
        async for message in pubsub.listen():
            # 'pmessage' is the type for pattern subscriptions (psubscribe)
            if message["type"] == "pmessage":
                expired_key = message["data"]

                # Ensure key is a string (handles both bytes and string clients)
                if isinstance(expired_key, bytes):
                    expired_key = expired_key.decode("utf-8")

                # Only process keys matching our lock format: seat_lock:show_id:seat_id
                if expired_key.startswith("seat_lock:"):
                    try:
                        # Extract IDs from key
                        parts = expired_key.split(":")
                        if len(parts) < 3:
                            continue

                        show_id, seat_id = parts[1], parts[2]
                        map_key = f"seat_map:{show_id}"

                        # 4. Use the MAIN redis_client pool for data commands
                        # We fetch the full map to find which seat number (e.g., 'A1')
                        # corresponds to the internal ID that just expired.
                        full_map_list = await redis_client.json().get(map_key, "$")

                        if not full_map_list:
                            continue

                        full_map = full_map_list[0]
                        target_seat_number = None

                        # Find the seat number matching the seat_id
                        for seat_num, data in full_map.items():
                            # We compare as strings to be safe against mixed types
                            if isinstance(data, dict) and str(data.get("id")) == str(seat_id):
                                target_seat_number = seat_num
                                break

                        if target_seat_number:
                            current_status = full_map[target_seat_number].get("status")

                            # Only reset if it's still 'locked' (not 'booked')
                            if current_status == "locked":
                                await redis_client.json().set(
                                    map_key,
                                    f"$.{target_seat_number}.status",
                                    "available"
                                )
                                print(f"✅ Reset: Seat {target_seat_number} (ID: {seat_id}) in show {show_id} is now available.")
                            else:
                                print(f"ℹ️  Skipped: Seat {target_seat_number} is already {current_status}.")

                    except Exception as e:
                        print(f"❌ Worker Error processing key {expired_key}: {e}")

    except asyncio.CancelledError:
        print("⚠️  Worker shutting down...")
        await pubsub.punsubscribe("__keyevent@0__:expired")
    finally:
        # 5. Clean up connection
        await pubsub.close()
