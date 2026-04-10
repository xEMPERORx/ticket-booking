from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PaymentInitiateRequest(BaseModel):
    show_id: int
    seat_numbers: list[str] = Field(..., min_length=1)


class PaymentSubmitRequest(BaseModel):
    session_id: str
    method: Literal["card", "upi", "wallet"]
    card_number: str | None = None
    card_holder: str | None = None
    expiry_month: int | None = None
    expiry_year: int | None = None
    cvv: str | None = None
    upi_id: str | None = None
    wallet_pin: str | None = None
