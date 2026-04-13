from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager
from html import escape
from typing import Annotated, Iterable

from fastapi import Depends
from jinja2 import Template
from sqlalchemy import select

from app.database.db import get_db
from app.models.db_model import EmailTemplateConfig
from sqlalchemy.ext.asyncio import AsyncSession

EMAIL_TEMPLATE = Template(
    """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        body {
            margin: 0;
            padding: 0;
            background: #07111f;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            color: #e5eefb;
        }
        .page {
            padding: 32px 16px;
            background:
                radial-gradient(circle at top left, rgba(86, 92, 255, 0.24), transparent 30%),
                radial-gradient(circle at top right, rgba(40, 196, 255, 0.18), transparent 26%),
                linear-gradient(180deg, #07111f 0%, #0b1730 100%);
        }
        .shell {
            max-width: 720px;
            margin: 0 auto;
            border-radius: 28px;
            overflow: hidden;
            background: rgba(10, 18, 36, 0.84);
            border: 1px solid rgba(255, 255, 255, 0.09);
            box-shadow: 0 24px 80px rgba(0, 0, 0, 0.45);
            backdrop-filter: blur(14px);
        }
        .hero {
            padding: 36px 34px 28px;
            background: linear-gradient(135deg, {{ accent_start }}, {{ accent_end }});
        }
        .eyebrow {
            display: inline-block;
            padding: 8px 12px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.18);
            font-size: 12px;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            font-weight: 700;
        }
        h1 {
            margin: 16px 0 10px;
            font-size: 34px;
            line-height: 1.08;
            letter-spacing: -0.03em;
        }
        .subtext {
            margin: 0;
            max-width: 560px;
            font-size: 16px;
            line-height: 1.6;
            color: rgba(255, 255, 255, 0.92);
        }
        .content {
            padding: 30px 34px 34px;
        }
        .panel {
            border-radius: 22px;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.08);
            padding: 22px;
            margin-bottom: 18px;
        }
        .detail-grid {
            width: 100%;
            border-collapse: collapse;
        }
        .detail-grid td {
            padding: 12px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            vertical-align: top;
        }
        .detail-grid tr:last-child td {
            border-bottom: none;
        }
        .label {
            display: block;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            color: #89a0bd;
            margin-bottom: 6px;
        }
        .value {
            font-size: 16px;
            color: #f5f8ff;
            font-weight: 700;
        }
        .button {
            display: inline-block;
            padding: 14px 20px;
            border-radius: 14px;
            text-decoration: none;
            font-weight: 700;
            color: #07111f;
            background: linear-gradient(135deg, #ffffff, #dff4ff);
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
        }
        .button.secondary {
            color: #e5eefb;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.12);
            box-shadow: none;
        }
        .footer {
            padding: 0 34px 30px;
            font-size: 12px;
            color: #89a0bd;
            line-height: 1.7;
        }
        .muted {
            color: #a8bed8;
        }
        @media (max-width: 640px) {
            .hero, .content, .footer { padding-left: 20px; padding-right: 20px; }
            h1 { font-size: 28px; }
        }
    </style>
</head>
<body>
    <div class="page">
        <div class="shell">
            <div class="hero">
                <span class="eyebrow">{{ eyebrow }}</span>
                <h1>{{ headline }}</h1>
                <p class="subtext">{{ subtext }}</p>
            </div>
            <div class="content">
                <div class="panel">
                    <table class="detail-grid">
                        {% for label, value in details %}
                        <tr>
                            <td>
                                <span class="label">{{ label }}</span>
                                <span class="value">{{ value }}</span>
                            </td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>

                {% if cta_url and cta_label %}
                <p style="margin: 0 0 14px;">
                    <a class="button" href="{{ cta_url }}">{{ cta_label }}</a>
                </p>
                {% endif %}

                {% if secondary_url and secondary_label %}
                <p style="margin: 0;">
                    <a class="button secondary" href="{{ secondary_url }}">{{ secondary_label }}</a>
                </p>
                {% endif %}
            </div>
            <div class="footer">
                <p style="margin: 0 0 10px;">{{ footer_line }}</p>
                <p style="margin: 0;" class="muted">{{ footer_note }}</p>
            </div>
        </div>
    </div>
</body>
</html>
"""
)

async def get_rendered_mail(slug: str, context: dict) -> str:
    # 2. Use 'async with' to handle the async generator
    async with asynccontextmanager(get_db)() as db:
        # 3. Use async-compatible select (SQLAlchemy 2.0 style)
        result = await db.execute(
            select(EmailTemplateConfig).where(EmailTemplateConfig.slug == slug)
        )
        config = result.scalars().first()

        if not config:
            raise ValueError(f"No email configuration found for slug: {slug}")

        return render_dynamic_email(config, context)

def render_dynamic_email(db_config: EmailTemplateConfig, context: dict) -> str:
    """
    db_config: The row from EmailTemplateConfig table
    context: A dictionary of variables like {"username": "Amit", "price": 500}
    """

    rendered_headline = Template(db_config.headline).render(**context)
    rendered_subtext = Template(db_config.subtext).render(**context)

    return _render_email(
        title=db_config.title,
        eyebrow=db_config.eyebrow,
        headline=rendered_headline,
        subtext=rendered_subtext,
        details=context.get("details", []),
        footer_line=db_config.footer_line,
        footer_note=db_config.footer_note,
        accent_start=db_config.accent_start,
        accent_end=db_config.accent_end,
        cta_label=db_config.cta_label,
        cta_url=context.get("cta_url",None),
        secondary_label=context.get("secondary_label",None),
        secondary_url=context.get("secondary_url",None),
    )



def _render_email(
    *,
    title: str,
    eyebrow: str,
    headline: str,
    subtext: str,
    details: list[tuple[str, str]],
    footer_line: str,
    footer_note: str,
    accent_start: str,
    accent_end: str,
    cta_label: str | None = None,
    cta_url: str | None = None,
    secondary_label: str | None = None,
    secondary_url: str | None = None,
) -> str:
    return EMAIL_TEMPLATE.render(
        title=title,
        eyebrow=eyebrow,
        headline=headline,
        subtext=subtext,
        details=details,
        footer_line=footer_line,
        footer_note=footer_note,
        accent_start=accent_start,
        accent_end=accent_end,
        cta_label=cta_label,
        cta_url=cta_url,
        secondary_label=secondary_label,
        secondary_url=secondary_url,
    )


def render_verification_email(username: str, verify_url: str) -> str:
    return _render_email(
        title="Verify your account",
        eyebrow="Account security",
        headline=f"Welcome, {escape(username)}. Finish verifying your account.",
        subtext="Click the button below to confirm your email address and activate your account.",
        details=[
            ("Action", "Email verification"),
            ("Security note", "This verification link expires soon for your protection."),
        ],
        footer_line="If you did not create this account, you can safely ignore this email.",
        footer_note="This message was generated automatically by the ticket booking platform.",
        accent_start="#3b82f6",
        accent_end="#8b5cf6",
        cta_label="Verify email",
        cta_url=verify_url,
    )


def render_password_reset_email(username: str, reset_url: str) -> str:
    return _render_email(
        title="Reset your password",
        eyebrow="Password reset",
        headline=f"Need a new password, {escape(username)}?",
        subtext="Use the secure link below to set a new password for your account.",
        details=[
            ("Action", "Password reset request"),
            ("Security note", "If you did not request this, ignore this email."),
        ],
        footer_line="For safety, the reset link is valid for a short time only.",
        footer_note="The link will expire automatically and cannot be reused.",
        accent_start="#f59e0b",
        accent_end="#ef4444",
        cta_label="Reset password",
        cta_url=reset_url,
    )


def render_booking_confirmation_email(
    *,
    booking_id: int,
    movie_title: str,
    show_time: str,
    seat_numbers: Iterable[str],
    price: float,
) -> str:
    seats = ", ".join(seat_numbers)
    return _render_email(
        title="Booking confirmed",
        eyebrow="Ticket issued",
        headline=f"Your seats for {escape(movie_title)} are confirmed.",
        subtext="Your payment cleared successfully and your booking has been created.",
        details=[
            ("Booking ID", f"#{booking_id}"),
            ("Movie", escape(movie_title)),
            ("Show time", escape(show_time)),
            ("Seats", escape(seats)),
            ("Amount paid", f"Rs {price:.2f}"),
        ],
        footer_line="Please show this email at the theater entrance.",
        footer_note="If you need help, contact support with your booking ID.",
        accent_start="#06b6d4",
        accent_end="#3b82f6",
    )


def render_booking_success_page(
    *,
    booking_id: int,
    movie_title: str,
    show_time: str,
    seat_numbers: Iterable[str],
    amount: float,
) -> str:
    seats = ", ".join(seat_numbers)
    return _render_email(
        title="Payment successful",
        eyebrow="Checkout complete",
        headline="Payment received. Your booking is now confirmed.",
        subtext="The ticket was generated after payment completed successfully.",
        details=[
            ("Booking ID", f"#{booking_id}"),
            ("Movie", escape(movie_title)),
            ("Show time", escape(show_time)),
            ("Seats", escape(seats)),
            ("Amount", f"Rs {amount:.2f}"),
        ],
        footer_line="Your ticket is ready. You can safely close this page.",
        footer_note="Thank you for booking with us.",
        accent_start="#14b8a6",
        accent_end="#2563eb",
    )


def render_payment_cancel_page(*, movie_title: str, seats: Iterable[str], amount: float) -> str:
    return _render_email(
        title="Payment cancelled",
        eyebrow="Checkout stopped",
        headline="No charge was made.",
        subtext="You can return to checkout and try again when you are ready.",
        details=[
            ("Movie", escape(movie_title)),
            ("Seats", escape(", ".join(seats))),
            ("Amount", f"Rs {amount:.2f}"),
        ],
        footer_line="Your seat lock stays active for a short period.",
        footer_note="If the lock expires, please reserve the seats again.",
        accent_start="#ef4444",
        accent_end="#f97316",
    )

def render_payment_checkout_page(session: dict, supported_cards: list[dict]) -> str:
    # We embed the card selection and a simulated "Pay" button into the template
    # Since this is a mock GUI, we link to the callback directly as per your router logic

    test_cards_info = " | ".join([f"{c['label']}: {c['number']}" for c in supported_cards])

    return _render_email(
        title="Secure Payment",
        eyebrow="Checkout",
        headline="Complete your payment",
        subtext=f"Please review your booking for <strong>{escape(session['movie_title'])}</strong> and proceed to payment.",
        details=[
            ("Amount Due", f"Rs {session['amount']:.2f}"),
            ("Seats", escape(", ".join(session['seat_numbers']))),
            ("Show Time", session['show_time']),
            ("Test Cards", test_cards_info),
        ],
        footer_line="Your session will expire in 15 minutes.",
        footer_note="Payments are processed securely. No real money is charged in mock mode.",
        accent_start="#4f46e5",
        accent_end="#06b6d4",
        cta_label="Pay Now (Simulated)",
        cta_url=session["callback_url"],
        secondary_label="Cancel Payment",
        secondary_url="/",
    )


def render_payment_result_page(
    title: str,
    eyebrow: str,
    headline: str,
    subtext: str,
    details: list[tuple[str, str]],
    accent_start: str,
    accent_end: str,
) -> str:
    # This handles errors like "Session Expired" or "Payment Failed"
    # while maintaining your specific visual style
    return _render_email(
        title=title,
        eyebrow=eyebrow,
        headline=headline,
        subtext=subtext,
        details=details,
        footer_line="If you believe this is an error, please contact support.",
        footer_note="Ticket Booking Platform Gateway Services",
        accent_start=accent_start,
        accent_end=accent_end,
        cta_label="Return to Home",
        cta_url="/",
    )
