from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.exceptions import BadRequestException


def validate_time_range(start: time, end: time, *, field_prefix: str = "") -> None:
    prefix = f"{field_prefix} " if field_prefix else ""
    if end <= start:
        raise BadRequestException(
            message=f"{prefix}End time must be after start time.",
            details={"start_time": start.isoformat(), "end_time": end.isoformat()},
        )


def validate_break_range(
    start: time,
    end: time,
    break_start: time | None,
    break_end: time | None,
) -> None:
    if break_start is None and break_end is None:
        return
    if break_start is None or break_end is None:
        raise BadRequestException(message="Both break_start and break_end must be provided together.")
    if break_end <= break_start:
        raise BadRequestException(message="Break end time must be after break start time.")
    if break_start < start or break_end > end:
        raise BadRequestException(message="Break period must fall within working period bounds.")


def periods_overlap(
    start_a: time,
    end_a: time,
    start_b: time,
    end_b: time,
) -> bool:
    return start_a < end_b and start_b < end_a


def validate_non_overlapping_periods(
    periods: list[tuple[time, time]],
) -> None:
    sorted_periods = sorted(periods, key=lambda item: item[0])
    for index in range(1, len(sorted_periods)):
        previous_end = sorted_periods[index - 1][1]
        current_start = sorted_periods[index][0]
        if current_start < previous_end:
            raise BadRequestException(
                message="Working periods cannot overlap on the same day.",
                details={
                    "period_a_end": previous_end.isoformat(),
                    "period_b_start": current_start.isoformat(),
                },
            )


def slot_overlaps_break(
    slot_start: time,
    slot_end: time,
    break_start: time | None,
    break_end: time | None,
) -> bool:
    if break_start is None or break_end is None:
        return False
    return slot_start < break_end and break_start < slot_end


def generate_period_slots(
    *,
    slot_date: date,
    period_start: time,
    period_end: time,
    break_start: time | None,
    break_end: time | None,
    duration_minutes: int,
    timezone: str,
    now: datetime,
) -> list[tuple[datetime, datetime]]:
    if duration_minutes <= 0:
        raise BadRequestException(message="Duration must be greater than zero.")

    tz = ZoneInfo(timezone)
    slots: list[tuple[datetime, datetime]] = []
    cursor = datetime.combine(slot_date, period_start, tzinfo=tz)
    period_end_dt = datetime.combine(slot_date, period_end, tzinfo=tz)
    step = timedelta(minutes=duration_minutes)

    while cursor + step <= period_end_dt:
        slot_end = cursor + step
        slot_start_time = cursor.timetz().replace(tzinfo=None)
        slot_end_time = slot_end.timetz().replace(tzinfo=None)

        if not slot_overlaps_break(slot_start_time, slot_end_time, break_start, break_end):
            if slot_end > now:
                slots.append((cursor, slot_end))
        cursor += step

    return slots


def datetimes_overlap(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
) -> bool:
    return start_a < end_b and start_b < end_a
