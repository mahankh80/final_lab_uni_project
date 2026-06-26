from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.enums import SlotStatus
from app.core.exceptions import BadRequestException
from app.models.time_slot import TimeSlot
from app.services.booking_service import BookingService


def test_slot_duration_must_match_service():
    service = BookingService(AsyncMock())
    slot = TimeSlot(
        id=MagicMock(),
        provider_id=MagicMock(),
        service_id=MagicMock(),
        start_datetime=datetime.now(UTC) + timedelta(hours=2),
        end_datetime=datetime.now(UTC) + timedelta(hours=3),
        duration_minutes=30,
        status=SlotStatus.AVAILABLE.value,
        is_active=True,
    )
    svc = MagicMock()
    svc.id = slot.service_id
    svc.provider_id = slot.provider_id
    svc.duration_minutes = 60

    with pytest.raises(BadRequestException):
        BookingService._validate_service_slot_alignment(svc, slot)
