import asyncio
from datetime import datetime
from datetime import timezone
from datetime import timedelta
from fastapi import Depends
from jinja2 import Template
from sqlalchemy import select
from app.database.db import get_db
from app.database.redis_db import redis_connect
from app.models.db_model import Booking, BookingStatus, Show
from app.queue.celery import app
from app.services.verify import mail_config
from app.services.verify.mail_config import create_message
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
import redis.asyncio as redis
from app.settings import Config
from sqlalchemy.orm import selectinload
from functools import wraps

DATABASE_URL = Config.DB_URL


engine = create_async_engine(DATABASE_URL,echo=True)
AsyncSessionLocal = async_sessionmaker(engine)
redis_client = redis.Redis(
        host=Config.REDIS_HOST,
        port=Config.REDIS_PORT,
        db=0,
        decode_responses=True
    )



def async_task(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        return asyncio.run(f(*args, **kwargs))
    return wrapper



@app.task(name="send_email_bg")
def send_email_bg(recipients: list[str], subject: str, body: str):

    message = create_message(recipients=recipients, subject=subject, body=body)
    async def _send():
        await mail_config.mail.send_message(message)

    try:
        asyncio.run(_send())
        print(f"Email sent to {recipients}")
    except Exception as e:
        print(f"Failed to send email: {e}")

HTML_TEMPLATE = """
                <html>
                    <body>
                        <h2>Movie Reminder! 🍿</h2>
                        <p>Hi {{ user_name }},</p>
                        <p>This is a reminder for your upcoming show: <strong>{{ movie_title }}</strong>.</p>
                        <p><strong>Time:</strong> {{ start_time }}</p>
                        <p><strong>Reminder Type:</strong> {{ reminder_type }}</p>
                        <p>Enjoy your movie!</p>
                    </body>
                </html>
                """

@app.task(bind=True, max_retries=3, name="send_reminder")
@async_task
async def send_reminder(self, booking_id: int, hours_before: int):
    redis_key = f"reminder:{hours_before}h:{booking_id}"

    if not await redis_client.set(redis_key, "sent", nx=True, ex=172800):
        return f"Already processed: {booking_id}"

    try:
        async with AsyncSessionLocal.begin() as session:
            stmt = (
                select(Booking)
                .options(
                    selectinload(Booking.user),
                    selectinload(Booking.show).selectinload(Show.movie)
                )
                .where(Booking.id == booking_id)
            )
            result = await session.execute(stmt)
            booking = result.scalar_one_or_none()

            if not booking or booking.status != BookingStatus.CONFIRMED:
                return f"Ineligible: {booking_id}"

            show_time = booking.show.start_time.strftime("%I:%M %p, %b %d")
            movie_title = booking.show.movie.title

            html_content = Template(HTML_TEMPLATE).render(
                user_name=booking.user.name,
                movie_title=movie_title,
                start_time=show_time,
                reminder_type=f"{hours_before} Hour"
            )

            message = create_message(
                recipients=[booking.user.email],
                subject=f"Reminder: {movie_title} starts in {hours_before} hours!",
                body=html_content
            )

            await mail_config.mail.send_message(message)
            return f"Success: {booking.user.email}"

    except Exception as exc:
        await redis_client.delete(redis_key)
        raise self.retry(exc=exc)


@app.task(name="trigger_reminder_checks")
@async_task
async def trigger_reminder_checks(hours_before: int):
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    upper_limit = now + timedelta(hours=hours_before)
    lower_limit = now + timedelta(hours=hours_before, minutes=-15)


    async with AsyncSessionLocal.begin() as session:
            stmt = (
                select(Booking.id)
                .join(Show)
                .where(
                    Show.start_time <= upper_limit,
                    Show.start_time > lower_limit,
                    Booking.status == BookingStatus.CONFIRMED
                )
            )
            result = await session.execute(stmt)
            booking_ids = result.scalars().all()

            for b_id in booking_ids:
                send_reminder.delay(b_id, hours_before)

            return f"Queued {len(booking_ids)} reminders."
