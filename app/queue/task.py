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

# db = Depends(get_db())
# redis = redis_connect()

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

# @app.task(bind=True, max_retries=3)
# def send_reminder(self, booking_id: int, hours_before: int):
#     redis_key = f"reminder:{hours_before}h:{booking_id}"

#     if not redis.set(redis_key, "sent", nx=True, ex=172800):
#         return

#     booking = db.get(Booking, booking_id)
#     if not booking or booking.status != BookingStatus.CONFIRMED:
#         return

#     user_email = booking.user.email
#     user_name = booking.user.name
#     movie_title = booking.show.movie.title
#     show_time = booking.show.start_time.strftime("%I:%M %p, %b %d")


#     template = Template(HTML_TEMPLATE)
#     html_content = template.render(
#         user_name=user_name,
#         movie_title=movie_title,
#         start_time=show_time,
#         reminder_type=f"{hours_before} Hour"
#     )

#     try:
#         subject = f"Reminder: {movie_title} starts in {hours_before} hours!"

#         message = create_message(
#             recipients=[user_email],
#             subject=subject,
#             body=html_content
#         )

#         async def _send():
#             await mail_config.mail.send_message(message)

#         asyncio.run(_send())
#         print(f"Successfully sent {hours_before}h reminder to {user_email}")

#     except Exception as exc:
#         redis.delete(redis_key)
#         print(f"Retrying email for {user_email} due to: {exc}")
#         raise self.retry(exc=exc, countdown=60)


# @app.task(name="trigger_reminder_checks")
# def trigger_reminder_checks(hours_before: int):
#     now = datetime.utcnow()
#     upper_limit = now + datetime.timedelta(hours=hours_before)
#     lower_limit = now + datetime.timedelta(hours=hours_before, minutes=-15)

#     stmt = (
#         select(Booking.id)
#         .join(Show)
#         .where(
#             Show.start_time <= upper_limit,
#             Show.start_time > lower_limit,
#             Booking.status == BookingStatus.CONFIRMED
#         )
#     )
#     booking_ids = db.execute(stmt).scalars().all()

#     for b_id in booking_ids:
#         send_reminder.delay(b_id, hours_before)
