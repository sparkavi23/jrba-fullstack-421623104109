
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


def calculate_price(price_per_hour, play_date, start_hour, hours):
    if price_per_hour <= 0:
        raise ValueError("Price must be greater than zero")

    if not 6 <= start_hour <= 21:
        raise ValueError("Start hour must be between 6 and 21")

    if not 1 <= hours <= 3 or start_hour + hours > 22:
        raise ValueError("Invalid booking duration")

    date = datetime.strptime(play_date, "%Y-%m-%d").date()

    rate = Decimal(str(price_per_hour))

    base_amount = rate * hours

    peak_amount = Decimal("0")
    for hour in range(start_hour, start_hour + hours):
        if hour >= 18:
            peak_amount += rate * Decimal("0.25")

    weekend_amount = Decimal("100") * hours if date.weekday() >= 5 else Decimal("0")

    subtotal = base_amount + peak_amount + weekend_amount

    gst = (subtotal * Decimal("0.18")).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )

    total = subtotal + gst

    return {
        "base_amount": float(base_amount),
        "peak_amount": float(peak_amount),
        "weekend_amount": float(weekend_amount),
        "subtotal": float(subtotal),
        "gst": int(gst),
        "total": int(total)
    }
