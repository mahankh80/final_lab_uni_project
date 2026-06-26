from app.core.enums import BookingStatus

# Valid status transitions: current_status -> set of allowed next statuses
BOOKING_TRANSITIONS: dict[BookingStatus, set[BookingStatus]] = {
    BookingStatus.PENDING: {
        BookingStatus.CONFIRMED,
        BookingStatus.REJECTED,
        BookingStatus.CANCELLED,
    },
    BookingStatus.CONFIRMED: {
        BookingStatus.CANCELLED,
        BookingStatus.COMPLETED,
        BookingStatus.NO_SHOW,
    },
    BookingStatus.REJECTED: set(),
    BookingStatus.CANCELLED: set(),
    BookingStatus.COMPLETED: set(),
    BookingStatus.NO_SHOW: set(),
}


def can_transition(current: BookingStatus, target: BookingStatus) -> bool:
    return target in BOOKING_TRANSITIONS.get(current, set())


def validate_transition(current: BookingStatus, target: BookingStatus) -> None:
    if not can_transition(current, target):
        raise ValueError(
            f"Invalid booking status transition from '{current.value}' to '{target.value}'."
        )


def requires_slot_release(status: BookingStatus) -> bool:
    return status in {BookingStatus.REJECTED, BookingStatus.CANCELLED}
