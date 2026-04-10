from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from typing import List

from app.models.db_model import SeatMaster
from app.repositories.manage.seat_master import SeatMasterRepository
from app.schema.manage import SeatMasterCreate, SeatMasterUpdate

class SeatService:
    def __init__(self, repo: SeatMasterRepository):
        self.repo = repo

    async def create_seat(self, seat_data: SeatMasterCreate) -> SeatMaster:
        """Adds a single physical seat to a screen"""
        
        screen_exists = await self.repo.screen_exists(seat_data.screen_id)
        if not screen_exists:
            raise HTTPException(status_code=404, detail="Screen not found")

        try:
            return await self.repo.create(seat_data)
        except IntegrityError:
            raise HTTPException(status_code=400, detail="Seat number already exists for this screen")



    async def bulk_create_seats(self, seats: List[SeatMasterCreate]):
        """Adds multiple seats at once"""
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
