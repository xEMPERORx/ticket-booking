from __future__ import annotations

from datetime import datetime, timezone


def normalize_card_number(card_number: str) -> str:
    return "".join(ch for ch in card_number if ch.isdigit())


def is_luhn_valid(card_number: str) -> bool:
    digits = normalize_card_number(card_number)
    if not digits.isdigit() or len(digits) < 13 or len(digits) > 19:
        return False

    checksum = 0
    for index, char in enumerate(digits[::-1]):
        value = int(char)
        if index % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        checksum += value
    return checksum % 10 == 0


def detect_card_brand(card_number: str) -> str:
    digits = normalize_card_number(card_number)
    if digits.startswith("4"):
        return "Visa"
    if digits.startswith(("51", "52", "53", "54", "55")):
        return "Mastercard"
    if digits.startswith(("34", "37")):
        return "American Express"
    if digits.startswith("6"):
        return "Discover"
    return "Card"


def validate_expiry(month: int | None, year: int | None) -> bool:
    if month is None or year is None:
        return False
    if month < 1 or month > 12:
        return False

    now = datetime.now(timezone.utc)
    return year > now.year or (year == now.year and month >= now.month)


def validate_cvv(cvv: str | None) -> bool:
    return bool(cvv and cvv.isdigit() and len(cvv) in {3, 4})


def validate_upi_id(upi_id: str | None) -> bool:
    return bool(upi_id and "@" in upi_id and len(upi_id) >= 5)


def validate_wallet_pin(wallet_pin: str | None) -> bool:
    return bool(wallet_pin and wallet_pin.isdigit() and len(wallet_pin) == 4)
