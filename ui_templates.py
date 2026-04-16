from __future__ import annotations
from contextlib import asynccontextmanager
from html import escape
from typing import  Iterable
from jinja2 import Template
from sqlalchemy import select
from app.database.db import get_db
from app.models.db_model import EmailTemplateConfig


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
    async with asynccontextmanager(get_db)() as db:
        result = await db.execute(
            select(EmailTemplateConfig).where(EmailTemplateConfig.slug == slug)
        )
        config = result.scalars().first()

        if not config:
            raise ValueError(f"No email configuration found for slug: {slug}")

        return render_dynamic_email(config, context)


def render_dynamic_email(db_config: EmailTemplateConfig, context: dict) -> str:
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
    session_id = escape(session["session_id"])
    movie_title = escape(session["movie_title"])
    show_time = escape(session["show_time"])
    seat_numbers = escape(", ".join(session["seat_numbers"]))
    amount = f"Rs {session['amount']:.2f}"

    card_options = "".join(
        f"<li><strong>{escape(card['label'])}</strong>: {escape(card['number'])}</li>"
        for card in supported_cards
    )

    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secure Payment</title>
    <style>
        body {{
            margin: 0;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            background:
                radial-gradient(circle at top left, rgba(79, 70, 229, 0.28), transparent 28%),
                radial-gradient(circle at top right, rgba(6, 182, 212, 0.22), transparent 26%),
                linear-gradient(180deg, #07111f 0%, #0b1730 100%);
            color: #e5eefb;
        }}
        .page {{ padding: 32px 16px; }}
        .shell {{ max-width: 920px; margin: 0 auto; }}
        .hero, .panel {{
            border: 1px solid rgba(255, 255, 255, 0.09);
            background: rgba(10, 18, 36, 0.84);
            box-shadow: 0 24px 80px rgba(0, 0, 0, 0.45);
            backdrop-filter: blur(14px);
            border-radius: 26px;
        }}
        .hero {{ padding: 34px; margin-bottom: 18px; }}
        .eyebrow {{
            display: inline-block;
            padding: 8px 12px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.14);
            font-size: 12px;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            font-weight: 700;
        }}
        h1 {{ margin: 16px 0 10px; font-size: 38px; letter-spacing: -0.04em; line-height: 1.05; }}
        .subtext {{ margin: 0; font-size: 16px; line-height: 1.6; color: #c8d7eb; max-width: 720px; }}
        .grid {{ display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 18px; }}
        .panel {{ padding: 24px; }}
        .summary {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-bottom: 20px;
        }}
        .summary div {{
            padding: 14px 16px;
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.06);
        }}
        .label {{ display: block; font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; color: #8ea4bf; margin-bottom: 6px; }}
        .value {{ font-size: 16px; font-weight: 700; color: #f5f8ff; }}
        .section-title {{ margin: 0 0 12px; font-size: 18px; }}
        .card-list {{ margin: 0; padding-left: 18px; color: #c8d7eb; line-height: 1.7; }}
        .form-grid {{ display: grid; gap: 12px; }}
        .field {{ display: grid; gap: 8px; }}
        .field label {{ font-size: 13px; color: #a8bed8; }}
        .field input, .field select {{
            width: 100%;
            box-sizing: border-box;
            padding: 14px 16px;
            border-radius: 14px;
            border: 1px solid rgba(255, 255, 255, 0.12);
            background: rgba(255, 255, 255, 0.05);
            color: #f5f8ff;
            outline: none;
        }}
        .field input::placeholder {{ color: #8194ad; }}
        .row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
        .method-group {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px; }}
        .method-group label {{
            padding: 12px;
            border-radius: 14px;
            border: 1px solid rgba(255, 255, 255, 0.12);
            background: rgba(255, 255, 255, 0.04);
            cursor: pointer;
            text-align: center;
        }}
        .method-group input {{ margin-right: 8px; }}
        .button {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 14px 18px;
            border: none;
            border-radius: 14px;
            font-weight: 800;
            color: #07111f;
            background: linear-gradient(135deg, #ffffff, #dff4ff);
            cursor: pointer;
        }}
        .button.secondary {{
            color: #e5eefb;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.12);
        }}
        .actions {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 8px; }}
        .note {{ font-size: 13px; color: #a8bed8; line-height: 1.6; }}
        .hidden {{ display: none; }}
        .status {{ margin-top: 12px; font-size: 14px; color: #c8d7eb; min-height: 20px; }}
        @media (max-width: 820px) {{
            .grid, .summary, .row, .method-group {{ grid-template-columns: 1fr; }}
            .hero {{ padding: 24px; }}
            h1 {{ font-size: 30px; }}
        }}
    </style>
</head>
<body>
    <div class="page">
        <div class="shell">
            <div class="hero">
                <span class="eyebrow">Checkout</span>
                <h1>Complete your payment</h1>
                <p class="subtext">Review your booking for <strong>{movie_title}</strong> and use one of the supported mock methods below. After successful validation the booking service will finalize your seats.</p>
            </div>

            <div class="grid">
                <div class="panel">
                    <div class="summary">
                        <div>
                            <span class="label">Amount due</span>
                            <span class="value">{amount}</span>
                        </div>
                        <div>
                            <span class="label">Show time</span>
                            <span class="value">{show_time}</span>
                        </div>
                        <div>
                            <span class="label">Seats</span>
                            <span class="value">{seat_numbers}</span>
                        </div>
                        <div>
                            <span class="label">Session</span>
                            <span class="value">{session_id}</span>
                        </div>
                    </div>

                    <h2 class="section-title">Payment method</h2>
                    <div class="method-group">
                        <label><input type="radio" name="method" value="card" checked> Card</label>
                        <label><input type="radio" name="method" value="upi"> UPI</label>
                        <label><input type="radio" name="method" value="wallet"> Wallet</label>
                    </div>

                    <form id="payment-form" class="form-grid">
                        <input type="hidden" id="session_id" value="{session_id}">

                        <div id="card-fields" class="form-grid">
                            <div class="field">
                                <label for="card_number">Card number</label>
                                <input id="card_number" name="card_number" placeholder="4242 4242 4242 4242" value="4242 4242 4242 4242">
                            </div>
                            <div class="field">
                                <label for="card_holder">Card holder</label>
                                <input id="card_holder" name="card_holder" placeholder="Jane Doe" value="Jane Doe">
                            </div>
                            <div class="row">
                                <div class="field">
                                    <label for="expiry_month">Expiry month</label>
                                    <input id="expiry_month" name="expiry_month" type="number" min="1" max="12" value="12">
                                </div>
                                <div class="field">
                                    <label for="expiry_year">Expiry year</label>
                                    <input id="expiry_year" name="expiry_year" type="number" min="2026" value="2030">
                                </div>
                            </div>
                            <div class="field">
                                <label for="cvv">CVV</label>
                                <input id="cvv" name="cvv" inputmode="numeric" placeholder="123" value="123">
                            </div>
                        </div>

                        <div id="upi-fields" class="form-grid hidden">
                            <div class="field">
                                <label for="upi_id">UPI ID</label>
                                <input id="upi_id" name="upi_id" placeholder="name@upi">
                            </div>
                        </div>

                        <div id="wallet-fields" class="form-grid hidden">
                            <div class="field">
                                <label for="wallet_pin">Wallet PIN</label>
                                <input id="wallet_pin" name="wallet_pin" inputmode="numeric" maxlength="4" placeholder="1234">
                            </div>
                        </div>

                        <div class="actions">
                            <button type="button" class="button" id="pay-btn">Pay now</button>
                            <a class="button secondary" href="/">Cancel payment</a>
                        </div>
                        <div class="status" id="status"></div>
                    </form>
                </div>

                <div class="panel">
                    <h2 class="section-title">Supported test cards</h2>
                    <ul class="card-list">{card_options}</ul>
                    <p class="note" style="margin-top: 16px;">This is a mock checkout. The submit step validates the payment method, writes the payment session back to Redis, and then redirects to booking finalization.</p>
                    <p class="note">If the seat lock has expired, the booking endpoint will reject the request even after a successful payment simulation.</p>
                </div>
            </div>
        </div>
    </div>

    <script>
        const methodInputs = document.querySelectorAll('input[name="method"]');
        const cardFields = document.getElementById('card-fields');
        const upiFields = document.getElementById('upi-fields');
        const walletFields = document.getElementById('wallet-fields');
        const statusNode = document.getElementById('status');
        const payButton = document.getElementById('pay-btn');

        function syncFields() {{
            const selected = document.querySelector('input[name="method"]:checked').value;
            cardFields.classList.toggle('hidden', selected !== 'card');
            upiFields.classList.toggle('hidden', selected !== 'upi');
            walletFields.classList.toggle('hidden', selected !== 'wallet');
        }}

        methodInputs.forEach((input) => input.addEventListener('change', syncFields));
        syncFields();

        payButton.addEventListener('click', async () => {{
            const selected = document.querySelector('input[name="method"]:checked').value;
            const payload = {{
                session_id: document.getElementById('session_id').value,
                method: selected,
                card_number: document.getElementById('card_number').value || null,
                card_holder: document.getElementById('card_holder').value || null,
                expiry_month: document.getElementById('expiry_month').value ? Number(document.getElementById('expiry_month').value) : null,
                expiry_year: document.getElementById('expiry_year').value ? Number(document.getElementById('expiry_year').value) : null,
                cvv: document.getElementById('cvv').value || null,
                upi_id: document.getElementById('upi_id').value || null,
                wallet_pin: document.getElementById('wallet_pin').value || null,
            }};

            statusNode.textContent = 'Processing payment...';
            payButton.disabled = true;

            try {{
                const response = await fetch('/payment/submit', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify(payload),
                }});

                const data = await response.json();
                if (!response.ok) {{
                    throw new Error(data.detail || 'Payment submission failed');
                }}

                window.location.href = data.callback_url;
            }} catch (error) {{
                statusNode.textContent = error.message;
                payButton.disabled = false;
            }}
        }});
    </script>
</body>
</html>
"""


def render_payment_result_page(
    title: str,
    eyebrow: str,
    headline: str,
    subtext: str,
    details: list[tuple[str, str]],
    accent_start: str,
    accent_end: str,
) -> str:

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
