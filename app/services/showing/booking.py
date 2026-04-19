import hashlib
import json
from sqlalchemy import UUID
from fastapi import HTTPException
import redis.asyncio as redis
from app.repositories.showing.booking import BookingRepository
from app.services.ticket_mail import send_booking_mail
from app.services.showing.pricing import calculate_total_amount


class BookingService:
    def __init__(self, repo: BookingRepository, redis_client: redis.Redis):
        self.repo = repo
        self.redis = redis_client

    async def _build_booking_response(self, booking) -> dict:
        return {
            "id": booking.id,
            "user_id": booking.user_id,
            "show_id": booking.show_id,
            "seat_numbers": await self.repo.get_booking_seat_numbers(booking.id),
            "status": booking.status,
            "booked_at": booking.booked_at,
        }

    async def finalize_booking(self, user_id: UUID, show_id: int, seat_numbers: list[str], x_idempotency_key: str):
        """Finalize the movie booking for one or more locked seats."""

        normalized_seat_numbers = list(dict.fromkeys(seat_numbers))
        if len(normalized_seat_numbers) != len(seat_numbers):
            raise HTTPException(status_code=400, detail="Duplicate seat numbers are not allowed")

        ## Check for idempotency
        payload = {
            "show_id": show_id,
            "seat_numbers": sorted(normalized_seat_numbers)
        }

        current_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode()
        ).hexdigest()

        redis_idemp_key = f"idemp_key:{x_idempotency_key}"

        cached_idem = await self.redis.get(redis_idemp_key)
        if cached_idem:
            cached_data = json.loads(cached_idem)
            if cached_data["hash"] != current_hash:
                raise HTTPException(status_code=400, detail="Key used with different data")
            booking = await self.repo.get_booking_by_id(cached_data["booking_id"])
            return await self._build_booking_response(booking)

        existing_db = await self.repo.get_idempotency_record(x_idempotency_key)
        if existing_db:
            if existing_db.request_hash != current_hash:
                raise HTTPException(status_code=400, detail="Key used with different data")
            if existing_db.status == "COMPLETED":
                await self.redis.setex(redis_idemp_key, 86400, json.dumps({"hash": current_hash, "booking_id": existing_db.booking_id}))
                booking = await self.repo.get_booking_by_id(existing_db.booking_id)
                return await self._build_booking_response(booking)
            raise HTTPException(status_code=409, detail="Request already in progress")


        ## Main booking logic
        map_key = f"seat_map:{show_id}"
        locked_show_seat_ids: list[int] = []

        for seat_number in normalized_seat_numbers:
            seat_data = await self.redis.json().get(map_key, f"$.{seat_number}")
            if not seat_data:
                raise HTTPException(status_code=404, detail=f"Seat {seat_number} not found")

            seat_info = seat_data[0]
            show_seat_id = seat_info["id"]

            lock_key = f"seat_lock:{show_id}:{show_seat_id}"
            current_holder = await self.redis.get(lock_key)

            if not current_holder or current_holder != str(user_id):
                raise HTTPException(status_code=403, detail="Seat lock expired")

            locked_show_seat_ids.append(show_seat_id)

        try:
            await self.repo.create_idempotency_lock(x_idempotency_key, current_hash)
            await self.repo.flush()

            for seat_number, show_seat_id in zip(normalized_seat_numbers, locked_show_seat_ids):
                updated_id = await self.repo.reserve_show_seat(show_seat_id)
                if not updated_id:
                    raise HTTPException(status_code=400, detail=f"Seat {seat_number} is already booked")

            new_booking = await self.repo.create_booking(user_id, show_id)
            await self.repo.add_booking_seats(new_booking.id, locked_show_seat_ids)

            user_email = await self.repo.get_user_email(user_id)

            show_payload = await self.repo.get_show_mail_payload(show_id)
            start_time, price, movie_title = show_payload
            total_amount = calculate_total_amount(price, len(normalized_seat_numbers))

            await self.repo.update_idempotency_success(x_idempotency_key, new_booking.id)

            await self.repo.commit()
            await self.repo.refresh_booking(new_booking)

            response_payload = {
                "id": new_booking.id,
                "user_id": new_booking.user_id,
                "show_id": new_booking.show_id,
                "seat_numbers": await self.repo.get_booking_seat_numbers(new_booking.id),
                "status": new_booking.status,
                "booked_at": new_booking.booked_at,
            }

        except HTTPException:
            await self.repo.rollback()
            raise

        except Exception as e:
            await self.repo.rollback()
            raise HTTPException(status_code=500, detail=str(e))

        try:
            for seat_number, show_seat_id in zip(normalized_seat_numbers, locked_show_seat_ids):
                await self.redis.json().set(map_key, f"$.{seat_number}.status", "booked")
                await self.redis.delete(f"seat_lock:{show_id}:{show_seat_id}")

            await self.redis.setex(redis_idemp_key, 86400, json.dumps({"hash": current_hash, "booking_id": new_booking.id}))

            formatted_time = start_time.strftime("%A, %d %b at %I:%M %p")
            await send_booking_mail(
                email=user_email,
                booking_id=new_booking.id,
                movie_title=movie_title,
                show_time=formatted_time,
                seat_number=", ".join(normalized_seat_numbers),
                price=float(total_amount)
            )
        except Exception as ex:
            raise HTTPException(status_code=404,detail={ex})

        return response_payload
