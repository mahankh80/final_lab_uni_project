import secrets
from datetime import UTC, datetime


def generate_booking_number(*, prefix: str = "BK") -> str:
    date_part = datetime.now(UTC).strftime("%Y%m%d")
    random_part = secrets.token_hex(3).upper()
    return f"{prefix}-{date_part}-{random_part}"
