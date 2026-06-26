from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def combine_local_datetime(slot_date: date, clock_time: time, timezone: str) -> datetime:
    tz = ZoneInfo(timezone)
    naive = datetime.combine(slot_date, clock_time)
    return naive.replace(tzinfo=tz)


def local_date_weekday(slot_date: date) -> int:
    return slot_date.weekday()


def ensure_timezone_aware(value: datetime, timezone: str) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=ZoneInfo(timezone))
    return value.astimezone(ZoneInfo(timezone))
