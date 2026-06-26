import uuid
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.enums import BookingStatus, PaymentRecordStatus, UserRole
from app.core.exceptions import ConflictException
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.payment import Payment
from app.models.user import User
from app.schemas.payment import CreatePaymentRequest
from app.core.enums import PaymentMethod
from app.services.payment_service import PaymentService


def _customer_user():
    user = User(
        id=uuid.uuid4(),
        full_name="Customer",
        email="c@example.com",
        password_hash="hash",
        is_active=True,
    )
    user.customer_profile = CustomerProfile(id=uuid.uuid4(), user_id=user.id, display_name="Customer")
    role = MagicMock()
    role.role.name = UserRole.CUSTOMER.value
    user.user_roles = [role]
    return user


@pytest.mark.asyncio
async def test_duplicate_payment_rejected():
    session = AsyncMock()
    service = PaymentService(session)
    service.payment_repo = AsyncMock()
    service.booking_repo = AsyncMock()
    service.notification_service = AsyncMock()

    booking = Booking(
        id=uuid.uuid4(),
        booking_number="BK-001",
        customer_id=uuid.uuid4(),
        provider_id=uuid.uuid4(),
        service_id=uuid.uuid4(),
        slot_id=uuid.uuid4(),
        booking_status=BookingStatus.CONFIRMED.value,
        booking_price=Decimal("100"),
    )
    booking.provider = MagicMock(user_id=uuid.uuid4())
    booking.customer = MagicMock(user_id=uuid.uuid4())
    service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)
    service.payment_repo.get_by_booking_id = AsyncMock(
        return_value=Payment(
            id=uuid.uuid4(),
            booking_id=booking.id,
            customer_id=booking.customer_id,
            amount=Decimal("100"),
            payment_method=PaymentMethod.ONLINE.value,
            status=PaymentRecordStatus.COMPLETED.value,
        )
    )

    user = _customer_user()
    user.customer_profile.id = booking.customer_id

    with pytest.raises(ConflictException):
        await service.create_payment(user, CreatePaymentRequest(booking_id=booking.id))
