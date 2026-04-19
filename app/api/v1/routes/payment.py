from __future__ import annotations

import json
import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependency_factory import get_booking_service
from app.database.db import get_db
from app.database.redis_db import redis_connect
from app.models.db_model import Movie, Show, User
from app.schema.payment import PaymentInitiateRequest, PaymentSubmitRequest
from app.services.auth.auth import get_current_user
from app.services.payment_gateway import (
    detect_card_brand,
    is_luhn_valid,
    normalize_card_number,
    validate_cvv,
    validate_expiry,
    validate_upi_id,
    validate_wallet_pin,
)
from app.services.showing.booking import BookingService
from app.services.showing.pricing import calculate_total_amount
from app.services.ui_templates import (
    render_booking_success_page,
    render_payment_cancel_page,
    render_payment_checkout_page,
    render_payment_result_page,
)


router = APIRouter(tags=["payment"])
redis = redis_connect()

SUPPORTED_CARDS = [
    {"label": "Visa test card", "number": "4242 4242 4242 4242", "note": "Valid Luhn, expires successfully"},
    {"label": "Mastercard test card", "number": "5555 5555 5555 4444", "note": "Valid Luhn, expires successfully"},
    {"label": "Amex test card", "number": "3782 822463 10005", "note": "Valid Luhn, 4-digit CVV accepted"},
    {"label": "Invalid test card", "number": "4111 1111 1111 1112", "note": "Fails checksum and should be rejected"},
]


async def _load_payment_session(session_id: str) -> dict | None:
    session_raw = await redis.get(f"payment_session:{session_id}")
    if not session_raw:
        return None
    return json.loads(session_raw)


async def _store_payment_session(session_id: str, payload: dict) -> None:
    await redis.setex(f"payment_session:{session_id}", 900, json.dumps(payload))


async def _get_show_context(db: AsyncSession, show_id: int) -> tuple[Show, str, Decimal]:
    result = await db.execute(
        select(Show, Movie.title)
        .join(Movie, Movie.id == Show.movie_id)
        .where(Show.id == show_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="Show not found")
    show, movie_title = row
    return show, movie_title, Decimal(str(show.base_price))


async def _collect_locked_seats(show_id: int, seat_numbers: list[str], user_id: str) -> tuple[list[int], list[str]]:
    map_key = f"seat_map:{show_id}"
    locked_show_seat_ids: list[int] = []
    normalized_seat_numbers = list(dict.fromkeys(seat_numbers))

    for seat_number in normalized_seat_numbers:
        seat_data = await redis.json().get(map_key, f"$.{seat_number}")
        if not seat_data:
            raise HTTPException(status_code=404, detail=f"Seat {seat_number} not found")

        seat_info = seat_data[0]
        show_seat_id = seat_info["id"]
        lock_key = f"seat_lock:{show_id}:{show_seat_id}"
        current_holder = await redis.get(lock_key)

        if not current_holder or current_holder != user_id:
            raise HTTPException(status_code=403, detail=f"Seat lock expired for {seat_number}")

        locked_show_seat_ids.append(show_seat_id)

    return locked_show_seat_ids, normalized_seat_numbers


@router.get("/mock-payment-gui", response_class=HTMLResponse)
async def mock_payment_page(session_id: str):
    session = await _load_payment_session(session_id)
    if not session:
        return HTMLResponse(
            render_payment_result_page(
                title="Session expired",
                eyebrow="Checkout session ended",
                headline="This checkout session is no longer available.",
                subtext="Please lock the seats again and start a new payment session.",
                details=[("Status", "Expired")],
                accent_start="#ef4444",
                accent_end="#f97316",
            ),
            status_code=200,
        )

    session["session_id"] = session_id
    session["callback_url"] = f"/payment/callback?status=success&session_id={session_id}"
    return HTMLResponse(render_payment_checkout_page(session=session, supported_cards=SUPPORTED_CARDS))


@router.post("/payment/initiate")
async def initiate_payment(
    payload: PaymentInitiateRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    show, movie_title, base_price = await _get_show_context(db, payload.show_id)
    locked_show_seat_ids, normalized_seat_numbers = await _collect_locked_seats(
        payload.show_id,
        payload.seat_numbers,
        str(user.id),
    )

    amount = calculate_total_amount(base_price, len(normalized_seat_numbers))
    session_id = f"pay_sess_{uuid.uuid4().hex}"
    session_data = {
        "user_id": str(user.id),
        "show_id": payload.show_id,
        "seat_numbers": normalized_seat_numbers,
        "locked_show_seat_ids": locked_show_seat_ids,
        "amount": float(amount),
        "movie_title": movie_title,
        "show_time": show.start_time.strftime("%A, %d %b at %I:%M %p"),
        "status": "pending",
    }
    await _store_payment_session(session_id, session_data)

    return {
        "session_id": session_id,
        "payment_url": f"/mock-payment-gui?session_id={session_id}",
        "amount": float(amount),
    }


@router.post("/payment/submit")
async def submit_payment(payload: PaymentSubmitRequest):
    session = await _load_payment_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Payment session expired")

    if payload.method == "card":
        card_number = normalize_card_number(payload.card_number or "")
        if not is_luhn_valid(card_number):
            raise HTTPException(status_code=400, detail="Invalid card number")
        if not validate_expiry(payload.expiry_month, payload.expiry_year):
            raise HTTPException(status_code=400, detail="Card is expired")
        if not validate_cvv(payload.cvv):
            raise HTTPException(status_code=400, detail="Invalid CVV")
        session["payment_brand"] = detect_card_brand(card_number)
    elif payload.method == "upi":
        if not validate_upi_id(payload.upi_id):
            raise HTTPException(status_code=400, detail="Invalid UPI ID")
    else:
        if not validate_wallet_pin(payload.wallet_pin):
            raise HTTPException(status_code=400, detail="Invalid wallet PIN")

    session["status"] = "success"
    session["payment_method"] = payload.method
    session["transaction_id"] = f"txn_{uuid.uuid4().hex}"
    await _store_payment_session(payload.session_id, session)

    return JSONResponse(
        content={
            "status": "success",
            "callback_url": f"/payment/callback?status=success&session_id={payload.session_id}",
        }
    )


@router.get("/payment/callback", response_class=HTMLResponse)
async def payment_callback(
    status: str,
    session_id: str,
    booking_service: Annotated[BookingService, Depends(get_booking_service)],
):
    session = await _load_payment_session(session_id)
    if not session:
        return HTMLResponse(
            render_payment_result_page(
                title="Session expired",
                eyebrow="Payment gateway",
                headline="Your payment session expired.",
                subtext="Start a new checkout session to try again.",
                details=[("Session", session_id)],
                accent_start="#ef4444",
                accent_end="#f97316",
            ),
            status_code=200,
        )

    if status != "success" or session.get("status") != "success":
        return HTMLResponse(
            render_payment_cancel_page(
                movie_title=session["movie_title"],
                seats=session["seat_numbers"],
                amount=session["amount"],
            ),
            status_code=200,
        )

    booking = await booking_service.finalize_booking(
        user_id=uuid.UUID(session["user_id"]),
        show_id=session["show_id"],
        seat_numbers=session["seat_numbers"],
        x_idempotency_key=session_id,
    )

    return HTMLResponse(
        render_booking_success_page(
            booking_id=booking["id"],
            movie_title=session["movie_title"],
            show_time=session["show_time"],
            seat_numbers=booking["seat_numbers"],
            amount=session["amount"],
        ),
        status_code=200,
    )
