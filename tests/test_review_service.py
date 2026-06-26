import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.enums import BookingStatus, UserRole
from app.core.exceptions import BadRequestException, ConflictException
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.review import Review
from app.models.user import User
from app.schemas.review import CreateReviewRequest
from app.services.review_service import ReviewService


def _customer_user(customer_id: uuid.UUID):
    user = User(
        id=uuid.uuid4(),
        full_name="Customer",
        email="c@example.com",
        password_hash="hash",
        is_active=True,
    )
    user.customer_profile = CustomerProfile(id=customer_id, user_id=user.id, display_name="Customer")
    role = MagicMock()
    role.role.name = UserRole.CUSTOMER.value
    user.user_roles = [role]
    return user


@pytest.mark.asyncio
async def test_review_requires_completed_booking():
    session = AsyncMock()
    service = ReviewService(session)
    service.review_repo = AsyncMock()
    service.booking_repo = AsyncMock()
    service.service_repo = AsyncMock()
    service.notification_service = AsyncMock()

    customer_id = uuid.uuid4()
    booking = Booking(
        id=uuid.uuid4(),
        booking_number="BK-001",
        customer_id=customer_id,
        provider_id=uuid.uuid4(),
        service_id=uuid.uuid4(),
        slot_id=uuid.uuid4(),
        booking_status=BookingStatus.PENDING.value,
        booking_price=Decimal("50"),
    )
    service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)
    service.review_repo.get_by_booking_id = AsyncMock(return_value=None)

    user = _customer_user(customer_id)
    with pytest.raises(BadRequestException):
        await service.create_review(user, CreateReviewRequest(booking_id=booking.id, rating=5))


@pytest.mark.asyncio
async def test_one_review_per_booking():
    session = AsyncMock()
    service = ReviewService(session)
    service.review_repo = AsyncMock()
    service.booking_repo = AsyncMock()
    service.service_repo = AsyncMock()
    service.notification_service = AsyncMock()

    customer_id = uuid.uuid4()
    booking = Booking(
        id=uuid.uuid4(),
        booking_number="BK-002",
        customer_id=customer_id,
        provider_id=uuid.uuid4(),
        service_id=uuid.uuid4(),
        slot_id=uuid.uuid4(),
        booking_status=BookingStatus.COMPLETED.value,
        booking_price=Decimal("50"),
    )
    service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)
    service.review_repo.get_by_booking_id = AsyncMock(
        return_value=Review(
            id=uuid.uuid4(),
            booking_id=booking.id,
            customer_id=customer_id,
            service_id=booking.service_id,
            provider_id=booking.provider_id,
            rating=4,
        )
    )

    user = _customer_user(customer_id)
    with pytest.raises(ConflictException):
        await service.create_review(user, CreateReviewRequest(booking_id=booking.id, rating=5))
