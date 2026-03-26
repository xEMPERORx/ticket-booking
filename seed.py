import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.database.db import DATABASE_URL
from app.models.db_model import Base, Movie, Theater, Screen, SeatMaster, Show, ShowSeat

# Database Setup
engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def seed_db():
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # 1. Add Movie
            movie = Movie(
                title="Inception", duration_mins=148, language="English",
                genre="Sci-Fi", rating="PG-13"
            )
            session.add(movie)
            await session.flush() # Get the ID for foreign keys

            # 2. Add Theater
            theater = Theater(
                name="Grand Cinema", city="Mumbai", address="123 Marine Drive"
            )
            session.add(theater)
            await session.flush()

            # 3. Add Screen
            screen = Screen(theater_id=theater.id, screen_no=1, capacity=20)
            session.add(screen)
            await session.flush()

            # 4. Add SeatMaster (Grid A1 to D5)
            seats = []
            for r in ['A', 'B', 'C', 'D']:
                for c in range(1, 6):
                    seats.append(SeatMaster(
                        screen_id=screen.id, seat_number=f"{r}{c}",
                        row_label=r, column_no=c,
                        seat_type="GOLD" if r == 'A' else "SILVER"
                    ))
            session.add_all(seats)
            await session.flush()

            # 5. Add Show
            start_time = datetime.now() + timedelta(days=1)
            show = Show(
                movie_id=movie.id, theater_id=theater.id, screen_id=screen.id,
                start_time=start_time,
                end_time=start_time + timedelta(minutes=150),
                base_price=Decimal("250.00")
            )
            session.add(show)
            await session.flush()

            # 6. Add ShowSeats (Initial Inventory)
            show_seats = [
                ShowSeat(show_id=show.id, seat_master_id=s.id, is_reserved=False)
                for s in seats
            ]
            session.add_all(show_seats)

        await session.commit()
        print("Database seeded directly successfully!")

if __name__ == "__main__":
    asyncio.run(seed_db())
