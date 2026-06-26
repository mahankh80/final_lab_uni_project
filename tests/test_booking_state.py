import pytest

from app.core.booking_state import can_transition, validate_transition
from app.core.enums import BookingStatus


class TestBookingStateMachine:
    def test_pending_to_confirmed(self) -> None:
        assert can_transition(BookingStatus.PENDING, BookingStatus.CONFIRMED)

    def test_pending_to_rejected(self) -> None:
        assert can_transition(BookingStatus.PENDING, BookingStatus.REJECTED)

    def test_pending_to_cancelled(self) -> None:
        assert can_transition(BookingStatus.PENDING, BookingStatus.CANCELLED)

    def test_confirmed_to_completed(self) -> None:
        assert can_transition(BookingStatus.CONFIRMED, BookingStatus.COMPLETED)

    def test_confirmed_to_cancelled(self) -> None:
        assert can_transition(BookingStatus.CONFIRMED, BookingStatus.CANCELLED)

    def test_completed_is_terminal(self) -> None:
        assert not can_transition(BookingStatus.COMPLETED, BookingStatus.CANCELLED)

    def test_rejected_is_terminal(self) -> None:
        assert not can_transition(BookingStatus.REJECTED, BookingStatus.CONFIRMED)

    def test_invalid_transition_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid booking status transition"):
            validate_transition(BookingStatus.COMPLETED, BookingStatus.PENDING)

    def test_pending_cannot_skip_to_completed(self) -> None:
        assert not can_transition(BookingStatus.PENDING, BookingStatus.COMPLETED)
