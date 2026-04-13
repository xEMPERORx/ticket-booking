from typing import Annotated
from fastapi import Depends
from jinja2 import Template
from app.database.db import get_db
from app.queue.task import send_email_bg
from app.services.ui_templates import get_rendered_mail, render_booking_confirmation_email
from sqlalchemy.ext.asyncio import AsyncSession


async def send_booking_mail( email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):

    context = {
        "movie_title": movie_title,
        "details": [
            ("Booking ID", f"#{booking_id}"),
            ("Movie", movie_title),
            ("Show time", show_time),
            ("Seats", seat_number),
            ("Amount paid", f"Rs {price:.2f}"),
        ]
    }

    html_content = await get_rendered_mail(slug="movie_booking", context=context)

    send_email_bg.delay(
        recipients=[email],
        subject=f"Your ticket is confirmed: {movie_title}",
        body=html_content
    )


def send_event_booking_mail(email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):
    html_content = render_booking_confirmation_email(
        booking_id=booking_id,
        movie_title=movie_title,
        show_time=show_time,
        seat_numbers=[seat_number],
        price=price,
    )

    send_email_bg.delay(
        recipients=[email],
        subject=f"Your ticket is confirmed: {movie_title}",
        body=html_content
    )
