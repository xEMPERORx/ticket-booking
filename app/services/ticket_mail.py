from jinja2 import Template
from app.queue.task import send_email_bg
from app.services.ui_templates import render_booking_confirmation_email



def send_booking_mail(email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):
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

# def send_event_booking_mail(email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):
#     template = Template(HTML_TEMPLATE)
#     html_content = template.render(
#         booking_id=booking_id,
#         movie_title=movie_title,
#         show_time=show_time,
#         seat_number=seat_number,
#         price=f"{price:.2f}"
#     )

#     send_email_bg.delay(
#         recipients=[email],
#         subject=f"🎬 Your Movie Ticket is Here!: {movie_title}",
#         body=html_content
#     )
