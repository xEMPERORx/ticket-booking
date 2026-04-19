import asyncio
from datetime import datetime
from datetime import timezone
from datetime import timedelta
from typing import Optional
from jinja2 import Template
from sqlalchemy import NullPool, select
from app.models.db_model import Booking, BookingStatus, Show
from app.queue.celery import app
from app.services.verify import mail_config
from app.services.verify.mail_config import create_message
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
import redis.asyncio as redis
from app.settings import Config
from sqlalchemy.orm import selectinload
from celery import Task

class AsyncDBTask(Task):
    _loop = None
    _engine = None
    _sessionmaker = None
    _redis_client = None

    @property
    def loop(self):
        cls = type(self)
        if cls._loop is None or cls._loop.is_closed():
            cls._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(cls._loop)
        return cls._loop

    @property
    def sessionmaker(self):
        cls = type(self)
        if cls._sessionmaker is None:
            cls._engine = create_async_engine(Config.DB_URL, echo=True, poolclass=NullPool)
            cls._sessionmaker = async_sessionmaker(cls._engine)
        return cls._sessionmaker

    @property
    def redis_client(self):
        cls = type(self)
        if cls._redis_client is None:
            cls._redis_client = redis.from_url(
                Config.REDIS_URL,
                decode_responses=True,
            )
        return cls._redis_client

    def __call__(self, *args, **kwargs):
        async def _run_with_session():
            async with self.sessionmaker() as db:
                return await self.run(db, *args, **kwargs)

        return self.loop.run_until_complete(_run_with_session())
async def _send_email_bg(recipients: list[str], subject: str, body: str):
    try:
        message = create_message(
            recipients=recipients,
            subject=subject,
            body=body
        )
        await mail_config.mail.send_message(message)
        return f"Email sent to {recipients}"
    except Exception as e:
        return f"Failed to send email: {e}"


@app.task(name="send_email_bg")
def send_email_bg(recipients: list[str], subject: str, body: str):
    return asyncio.run(_send_email_bg(recipients, subject, body))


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

async def _send_reminder(db, booking_id: int, hours_before: Optional[int] = None):
    if hours_before is None:
        return "No hour provided"
    redis_key = f"reminder:{hours_before}h:{booking_id}"
    redis_client = AsyncDBTask().redis_client

    try:
        if not await redis_client.set(redis_key, "sent", nx=True, ex=172800):
            return f"Already processed: {booking_id}"

        stmt = (
            select(Booking)
            .options(
                selectinload(Booking.user),
                selectinload(Booking.show).selectinload(Show.movie)
            )
            .where(Booking.id == booking_id)
        )
        result = await db.execute(stmt)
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

    except Exception:
        await redis_client.delete(redis_key)
        raise


@app.task(base=AsyncDBTask, bind=True, name="send_reminder", max_retries=3)
async def send_reminder(self, db, booking_id: int, hours_before: Optional[int] = None):
    try:
        return await _send_reminder(db, booking_id, hours_before)
    except Exception as exc:
        raise self.retry(exc=exc)


async def _trigger_reminder_checks(db, hours_before: Optional[int] = None):
    if hours_before is None:
        return "No hour provided"

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    upper_limit = now + timedelta(hours=hours_before)
    lower_limit = now + timedelta(hours=hours_before, minutes=-15)



    stmt = (
        select(Booking.id)
        .join(Show)
        .where(
            Show.start_time <= upper_limit,
            Show.start_time > lower_limit,
            Booking.status == BookingStatus.CONFIRMED
        )
    )
    result = await db.execute(stmt)
    booking_ids = result.scalars().all()

    for b_id in booking_ids:
        app.send_task("send_reminder", args=[b_id, hours_before])

    return f"Queued {len(booking_ids)}"


@app.task(base=AsyncDBTask, name="trigger_reminder_checks")
async def trigger_reminder_checks(db, hours_before: Optional[int] = None):
    return await _trigger_reminder_checks(db, hours_before)
