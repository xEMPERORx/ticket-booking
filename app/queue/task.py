from datetime import datetime
from datetime import timezone
from datetime import timedelta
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
from asgiref.sync import async_to_sync
from celery import Task

DATABASE_URL = Config.DB_URL


engine = create_async_engine(DATABASE_URL,echo=True, poolclass=NullPool)
AsyncSessionLocal = async_sessionmaker(engine)
redis_client = redis.Redis(
        host=Config.REDIS_HOST,
        port=Config.REDIS_PORT,
        db=0,
        decode_responses=True
    )


class AsyncDBTask(Task):
    """
    Base task that handles the async event loop and
    provides a database session automatically.
    """
    def __call__(self, *args, **kwargs):
        async def _run_with_session():
            async with AsyncSessionLocal() as session:
                return await self.run(session, *args, **kwargs)
        return async_to_sync(_run_with_session)()

@app.task(base=AsyncDBTask, name="send_email_bg")
async def send_email_bg(session, recipients: list[str], subject: str, body: str):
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

@app.task(base=AsyncDBTask, bind=True, name="send_reminder", max_retries=3)
async def send_reminder(self, session, booking_id: int, hours_before: int = None):
    if hours_before is None:
        return "No hour provided"
    redis_key = f"reminder:{hours_before}h:{booking_id}"

    if not await redis_client.set(redis_key, "sent", nx=True, ex=172800):
        return f"Already processed: {booking_id}"

    try:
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


@app.task(base=AsyncDBTask, name="trigger_reminder_checks")
async def trigger_reminder_checks(session, hours_before: int=None):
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
    result = await session.execute(stmt)
    booking_ids = result.scalars().all()

    for b_id in booking_ids:
        send_reminder.delay(b_id, hours_before)

    return f"Queued {len(booking_ids)}"
