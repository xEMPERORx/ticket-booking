import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

# Adjust imports to match your project structure
from app.core.esclient import es_client

from app.models.db_model import Base, EmailTemplateConfig, Movie, Theater, Screen, SeatMaster, Show, ShowSeat, User
from app.services.auth.auth import get_password_hash
from app.settings import Config

DATABASE_URL = Config.DB_URL

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

from sqlalchemy import delete

async def seed_db():
    async with AsyncSessionLocal() as session:
        print("Cleaning up old data...")
        # Add EmailTemplateConfig to your cleanup list
        await session.execute(delete(EmailTemplateConfig))
        await session.execute(delete(ShowSeat))
        await session.execute(delete(Show))
        await session.execute(delete(SeatMaster))
        await session.execute(delete(Screen))
        await session.execute(delete(Movie))
        await session.execute(delete(Theater))
        await session.execute(delete(User))

        # 1. Seed Email Templates
        templates = [
            EmailTemplateConfig(
                slug="verification",
                title="Verify your account",
                eyebrow="Account security",
                headline="Welcome, {{ username }}. Finish verifying your account.",
                subtext="Click the button below to confirm your email address and activate your account.",
                accent_start="#3b82f6",
                accent_end="#8b5cf6",
                cta_label="Verify email",
                footer_line="If you did not create this account, you can safely ignore this email.",
                footer_note="This message was generated automatically."
            ),
            EmailTemplateConfig(
                slug="password_reset",
                title="Reset your password",
                eyebrow="Password reset",
                headline="Need a new password, {{ username }}?",
                subtext="Use the secure link below to set a new password for your account.",
                accent_start="#f59e0b",
                accent_end="#ef4444",
                cta_label="Reset password",
                footer_line="The reset link is valid for a short time only.",
                footer_note="If you didn't request this, please secure your account."
            ),
            EmailTemplateConfig(
                slug="movie_booking",
                title="Booking confirmed",
                eyebrow="Ticket issued",
                headline="Your seats for {{ title }} are confirmed!",
                subtext="Get the popcorn ready! Your payment was successful.",
                accent_start="#06b6d4",
                accent_end="#3b82f6",
                cta_label="View Tickets",
                footer_line="Please show this email at the theater entrance.",
                footer_note="Thank you for booking with Dhurandhar Cinemas."
            ),
            EmailTemplateConfig(
                slug="event_booking",
                title="Event Registered",
                eyebrow="Exclusive Access",
                headline="You're going to {{ title }}!",
                subtext="Your spot is reserved. We look forward to seeing you there.",
                accent_start="#14b8a6",
                accent_end="#2563eb",
                cta_label="Event Details",
                footer_line="Check the event guidelines attached to your profile.",
                footer_note="This is a system generated confirmation."
            )
        ]
        session.add_all(templates)

        # 2. START SEEDING
        # Create User
        user = User(
            id=uuid.uuid4(),
            username="test_user",
            email="test@example.com",
            password=get_password_hash("password123"),
            is_verified=True
        )
        session.add(user)

        # Movies (including the 'Dhur' ones)
        movies = [
            Movie(title="Inception", duration_mins=148, language="English", genre="Sci-Fi", rating="PG-13"),
            Movie(title="Dhurandhar", duration_mins=130, language="Hindi", genre="Action", rating="UA"),
            Movie(title="The Dark Knight", duration_mins=152, language="English", genre="Action", rating="PG-13"),
            Movie(title="Interstellar", duration_mins=169, language="English", genre="Sci-Fi", rating="PG-13"),
            Movie(title="Dhurandhar Returns", duration_mins=140, language="Hindi", genre="Drama", rating="U")
        ]
        session.add_all(movies)

        # Theaters
        theaters = [
            Theater(name="Grand Cinema", city="Mumbai", address="123 Marine Drive"),
            Theater(name="Dhurandhar Cinemas", city="Pune", address="MG Road"),
            Theater(name="PVR Icon", city="Mumbai", address="Phoenix Mall")
        ]
        session.add_all(theaters)

        await session.commit()
        # Refresh to get IDs for ES and Shows
        for m in movies: await session.refresh(m)
        for t in theaters: await session.refresh(t)

        # 3. SYNC TO ELASTICSEARCH
        for m in movies:
            await es_client.index(index="search_index", id=f"movie_{m.id}",
                                  document={"id": m.id, "type": "movie", "name": m.title, "genre": m.genre, "rating": m.rating},refresh=True)

        for t in theaters:
            await es_client.index(index="search_index", id=f"theater_{t.id}",
                                  document={"id": t.id, "type": "theater", "name": t.name, "city": t.city, "address": t.address},refresh=True)

        print("Successfully cleared and re-seeded DB and Elasticsearch!")

if __name__ == "__main__":
    asyncio.run(seed_db())
