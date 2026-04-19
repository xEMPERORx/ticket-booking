from decimal import Decimal


def calculate_total_amount(unit_price, quantity: int) -> Decimal:
    return Decimal(str(unit_price)) * quantity