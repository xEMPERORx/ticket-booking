from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from typing import List

from app.models.db_model import SeatMaster
from app.repositories.manage.seat_master import SeatMasterRepository
from app.schema.manage import SeatMasterCreate, SeatMasterUpdate

class SeatService:
    def __init__(self, repo: SeatMasterRepository):
        self.repo = repo

    async def _ensure_screen_capacity(self, screen_id: int, seats_to_add: int) -> None:
        screen = await self.repo.get_screen_by_id(screen_id)
        if not screen:
            raise HTTPException(status_code=404, detail="Screen not found")

        existing_count = await self.repo.count_by_screen(screen_id)
        if existing_count + seats_to_add > screen.capacity:
            raise HTTPException(status_code=400, detail="Generated seats exceed the screen capacity")

    async def create_seat(self, seat_data: SeatMasterCreate) -> SeatMaster:
        """Adds a single physical seat to a screen"""

        await self._ensure_screen_capacity(seat_data.screen_id, 1)

        try:
            return await self.repo.create(seat_data)
        except IntegrityError:
            raise HTTPException(status_code=400, detail="Seat number already exists for this screen")



    async def bulk_create_seats(self, seats: List[SeatMasterCreate]):
        """Adds multiple seats at once"""
        if not seats:
            raise HTTPException(status_code=400, detail="No seats provided")

        screen_ids = {seat.screen_id for seat in seats}
        if len(screen_ids) != 1:
            raise HTTPException(status_code=400, detail="All seats must belong to the same screen")

        screen_id = screen_ids.pop()
        await self._ensure_screen_capacity(screen_id, len(seats))

        try:
            created_count = await self.repo.bulk_create(seats)
            return {"detail": f"Successfully created {created_count} seats"}
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Bulk creation failed: {str(e)}")



    async def get_seats_by_screen(self, screen_id: int):
        """fetch physical seat of a screen"""
        return await self.repo.list_by_screen(screen_id)


    async def update_seat(self, seat_id: int, seat_data: SeatMasterUpdate):
        """update a single physical seat to a screen"""
        db_seat = await self.repo.get_by_id(seat_id)
        if not db_seat:
            raise HTTPException(status_code=404, detail="Seat not found")

        update_data = seat_data.model_dump(exclude_unset=True)
        return await self.repo.update(db_seat, update_data)
