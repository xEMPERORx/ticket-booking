from app.queue.task import send_email_bg
from app.services.ui_templates import get_rendered_mail



async def send_booking_mail(
    email: str,
    booking_id: int,
    movie_title: str,
    show_time: str,
    seat_number: str,
    price: float):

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


async def send_event_seated_mail(
    email: str,
    booking_id: int,
    event_title: str,
    venue_name: str,
    show_time: str,
    seat_numbers: str,
    price: float
):
    context = {
        "title": event_title,
        "details": [
            ("Booking ID", f"#{booking_id}"),
            ("Venue", venue_name),
            ("Show Time", show_time),
            ("Seats", seat_numbers),
            ("Total Paid", f"Rs {price:.2f}"),
        ]
    }

    html_content = await get_rendered_mail(slug="event_booking", context=context)
    send_email_bg.delay(
        recipients=[email],
        subject=f"Tickets Confirmed: {event_title}",
        body=html_content
    )

async def send_event_section_mail(
    email: str,
    booking_id: int,
    event_title: str,
    venue_name: str,
    show_time: str,
    section_name: str,
    quantity: int,
    price: float
):
    context = {
        "title": event_title,
        "details": [
            ("Booking ID", f"#{booking_id}"),
            ("Venue", venue_name),
            ("Show Time", show_time),
            ("Section", section_name),
            ("Quantity", f"{quantity} Person(s)"),
            ("Total Paid", f"Rs {price:.2f}"),
        ]
    }

    html_content = await get_rendered_mail(slug="event_booking", context=context)
    send_email_bg.delay(
        recipients=[email],
        subject=f"Reservation Confirmed: {event_title}",
        body=html_content
    )
