from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from typing import List

from app.models.db_model import SeatMaster, Screen
from app.schema.manage import SeatMasterCreate, SeatMasterUpdate

class SeatService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_seat(self, seat_data: SeatMasterCreate) -> SeatMaster:
        """Adds a single physical seat to a screen"""

        screen_check = await self.db.scalar(select(Screen).where(Screen.id == seat_data.screen_id))
        if not screen_check:
            raise HTTPException(status_code=404, detail="Screen not found")

        try:
            new_seat = SeatMaster(**seat_data.model_dump())
            self.db.add(new_seat)
            await self.db.commit()
            await self.db.refresh(new_seat)
            return new_seat
        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(status_code=400, detail="Seat number already exists for this screen")



    async def bulk_create_seats(self, seats: List[SeatMasterCreate]):
        """Adds multiple seats at once"""
        new_seats = [SeatMaster(**s.model_dump()) for s in seats]
        try:
            self.db.add_all(new_seats)
            await self.db.commit()
            return {"detail": f"Successfully created {len(new_seats)} seats"}
        except Exception as e:
            await self.db.rollback()
            raise HTTPException(status_code=400, detail=f"Bulk creation failed: {str(e)}")



    async def get_seats_by_screen(self, screen_id: int):
        """fetch physical seat of a screen"""
        result = await self.db.execute(
            select(SeatMaster)
            .options(joinedload(SeatMaster.screen))
            .where(SeatMaster.screen_id == screen_id)
            .order_by(SeatMaster.row_label, SeatMaster.column_no)
        )
        return result.scalars().unique().all()


    async def update_seat(self, seat_id: int, seat_data: SeatMasterUpdate):
        """update a single physical seat to a screen"""
        db_seat = await self.db.scalar(select(SeatMaster).where(SeatMaster.id == seat_id))
        if not db_seat:
            raise HTTPException(status_code=404, detail="Seat not found")

        for key, value in seat_data.model_dump(exclude_unset=True).items():
            setattr(db_seat, key, value)

        await self.db.commit()
        await self.db.refresh(db_seat)
        return db_seat
