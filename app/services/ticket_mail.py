from app.queue.task import send_email_bg
from jinja2 import Template

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { margin: 0; padding: 0; background-color: #1a1a1a; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; }
        .container { max-width: 600px; margin: 30px auto; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }

        /* Header Section */
        .header { background: linear-gradient(135deg, #e50914 0%, #8e060c 100%); padding: 40px 20px; text-align: center; color: #ffffff; }
        .header h1 { margin: 0; font-size: 32px; text-transform: uppercase; letter-spacing: 4px; font-weight: 900; }
        .header p { margin: 10px 0 0; opacity: 0.9; font-size: 14px; }

        /* Movie Title Section */
        .movie-info { padding: 30px; text-align: center; border-bottom: 2px dashed #eeeeee; position: relative; }
        .movie-title { font-size: 28px; font-weight: 800; color: #1a1a1a; margin: 0; text-transform: capitalize; }

        /* Ticket Detail Grid */
        .details-table { width: 100%; padding: 20px; border-spacing: 0; }
        .detail-box { padding: 15px; text-align: left; }
        .label { font-size: 11px; color: #999; text-transform: uppercase; letter-spacing: 1px; font-weight: bold; margin-bottom: 5px; display: block; }
        .value { font-size: 16px; color: #1a1a1a; font-weight: 700; }

        /* Price Tag */
        .price-section { background-color: #f9f9f9; padding: 20px; text-align: center; border-radius: 0 0 16px 16px; }
        .total-price { font-size: 36px; color: #e50914; font-weight: 900; margin: 0; }
        .total-label { font-size: 12px; color: #666; text-transform: uppercase; }

        /* Ticket "Notches" (Visual decoration) */
        .notch-left, .notch-right { height: 30px; width: 15px; background-color: #1a1a1a; position: absolute; top: -15px; border-radius: 0 15px 15px 0; }
        .notch-left { left: 0; }
        .notch-right { right: 0; border-radius: 15px 0 0 15px; }

        /* Button */
        .btn { display: inline-block; padding: 16px 35px; background-color: #e50914; color: #ffffff !important; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 14px; margin: 25px 0; box-shadow: 0 4px 15px rgba(229, 9, 20, 0.3); }

        .footer { text-align: center; padding: 20px; font-size: 11px; color: #777; line-height: 1.5; }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>ADMIT ONE</h1>
            <p>Booking Confirmed • Enjoy Your Movie</p>
        </div>

        <!-- Movie Info -->
        <div class="movie-info">
            <div class="movie-title">{{ movie_title }}</div>
            <p style="color: #666; margin: 5px 0 0;">Booking ID: #{{ booking_id }}</p>
            <div class="notch-left"></div>
            <div class="notch-right"></div>
        </div>

        <!-- Details -->
        <table class="details-table">
            <tr>
                <td class="detail-box">
                    <span class="label">Date & Time</span>
                    <div class="value">{{ show_time }}</div>
                </td>
                <td class="detail-box" style="text-align: right;">
                    <span class="label">Seat Number</span>
                    <div class="value" style="color: #e50914;">{{ seat_number }}</div>
                </td>
            </tr>
        </table>

        <!-- Action & Price -->
        <div class="price-section">
            <span class="total-label">Amount Paid</span>
            <div class="total-price">Rs{{ price }}</div>
        </div>

        <div class="footer">
            Please show this email at the theater entrance.<br>
            © 2024 Premium Cinema Experience. All rights reserved.
        </div>
    </div>
</body>
</html>
"""



def send_booking_mail(email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):
    template = Template(HTML_TEMPLATE)
    html_content = template.render(
        booking_id=booking_id,
        movie_title=movie_title,
        show_time=show_time,
        seat_number=seat_number,
        price=f"{price:.2f}"
    )

    send_email_bg.delay(
        recipients=[email],
        subject=f"🎬 Your Movie Ticket is Here!: {movie_title}",
        body=html_content
    )

def send_event_booking_mail(email: str, booking_id: int, movie_title: str, show_time: str, seat_number: str, price: float):
    template = Template(HTML_TEMPLATE)
    html_content = template.render(
        booking_id=booking_id,
        movie_title=movie_title,
        show_time=show_time,
        seat_number=seat_number,
        price=f"{price:.2f}"
    )

    send_email_bg.delay(
        recipients=[email],
        subject=f"🎬 Your Movie Ticket is Here!: {movie_title}",
        body=html_content
    )
