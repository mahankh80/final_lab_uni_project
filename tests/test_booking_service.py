import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.enums import BookingStatus, SlotStatus, UserRole
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.models.user import User
from app.schemas.booking import CancelBookingRequest, CreateBookingRequest
from app.services.booking_service import BookingService


def _future_slot(**overrides) -> TimeSlot:
    now = datetime.now(UTC)
    slot = TimeSlot(
        id=uuid.uuid4(),
        provider_id=uuid.uuid4(),
        service_id=uuid.uuid4(),
        start_datetime=now + timedelta(hours=4),
        end_datetime=now + timedelta(hours=5),
        duration_minutes=60,
        status=SlotStatus.AVAILABLE.value,
        is_active=True,
    )
    for key, value in overrides.items():
        setattr(slot, key, value)
    return slot


def _active_service(provider_id: uuid.UUID, service_id: uuid.UUID) -> Service:
    provider = ProviderProfile(
        id=provider_id,
        user_id=uuid.uuid4(),
        display_name="Test Provider",
    )
    service = Service(
        id=service_id,
        provider_id=provider_id,
        category_id=uuid.uuid4(),
        title="Test Service",
        slug="test-service",
        price=Decimal("50.00"),
        duration_minutes=60,
        is_active=True,
        deleted_at=None,
        total_bookings=0,
    )
    service.provider = provider
    return service


def _attach_role(user: User, role: UserRole) -> User:
    user_role = MagicMock()
    user_role.role = MagicMock()
    user_role.role.name = role.value
    user.user_roles = [user_role]
    return user


def _customer_user(customer_id: uuid.UUID | None = None) -> User:
    profile_id = customer_id or uuid.uuid4()
    user = User(
        id=uuid.uuid4(),
        email="customer@example.com",
        password_hash="hash",
        is_active=True,
    )
    user.customer_profile = CustomerProfile(
        id=profile_id,
        user_id=user.id,
        display_name="Test Customer",
    )
    return _attach_role(user, UserRole.CUSTOMER)


def _provider_user(provider_id: uuid.UUID) -> User:
    user = User(
        id=uuid.uuid4(),
        email="provider@example.com",
        password_hash="hash",
        is_active=True,
    )
    user.provider_profile = ProviderProfile(
        id=provider_id,
        user_id=user.id,
        display_name="Test Provider",
    )
    return _attach_role(user, UserRole.PROVIDER)


def _booking_entity(
    *,
    provider_id: uuid.UUID,
    customer_id: uuid.UUID,
    slot: TimeSlot,
    status: BookingStatus = BookingStatus.PENDING,
) -> Booking:
    booking = Booking(
        id=uuid.uuid4(),
        booking_number="BK-TEST-001",
        customer_id=customer_id,
        provider_id=provider_id,
        service_id=slot.service_id,
        slot_id=slot.id,
        booking_status=status.value,
        payment_status="unpaid",
        booking_price=Decimal("50.00"),
    )
    booking.customer = CustomerProfile(id=customer_id, user_id=uuid.uuid4(), display_name="Customer")
    booking.provider = ProviderProfile(id=provider_id, user_id=uuid.uuid4(), display_name="Provider")
    booking.service = _active_service(provider_id, slot.service_id)
    booking.slot = slot
    booking.created_at = datetime.now(UTC)
    booking.updated_at = datetime.now(UTC)
    return booking


@pytest.fixture
def session() -> AsyncMock:
    mock = AsyncMock()
    mock.flush = AsyncMock()
    return mock


@pytest.fixture
def booking_service(session: AsyncMock) -> BookingService:
    service = BookingService(session)
    service.booking_repo = AsyncMock()
    service.time_slot_repo = AsyncMock()
    service.service_repo = AsyncMock()
    service.scheduling_service = AsyncMock()
    service.scheduling_service._expire_stale_slots = AsyncMock()
    service.scheduling_service.release_slot_for_cancelled_booking = AsyncMock()
    return service


class TestSlotValidation:
    def test_rejects_expired_slot(self) -> None:
        slot = _future_slot(
            start_datetime=datetime.now(UTC) - timedelta(hours=2),
            end_datetime=datetime.now(UTC) - timedelta(hours=1),
            status=SlotStatus.EXPIRED.value,
        )
        with pytest.raises(BadRequestException, match="expired"):
            BookingService._validate_slot_for_booking(slot)

    def test_rejects_booked_slot(self) -> None:
        slot = _future_slot(status=SlotStatus.BOOKED.value)
        with pytest.raises(ConflictException, match="already booked"):
            BookingService._validate_slot_for_booking(slot)

    def test_rejects_blocked_slot(self) -> None:
        slot = _future_slot(status=SlotStatus.BLOCKED.value)
        with pytest.raises(BadRequestException, match="blocked"):
            BookingService._validate_slot_for_booking(slot)

    def test_rejects_inactive_slot(self) -> None:
        slot = _future_slot(is_active=False)
        with pytest.raises(BadRequestException, match="deactivated"):
            BookingService._validate_slot_for_booking(slot)

    def test_accepts_available_slot(self) -> None:
        slot = _future_slot()
        BookingService._validate_slot_for_booking(slot)


class TestCreateBooking:
    @pytest.mark.asyncio
    async def test_successful_booking(self, booking_service: BookingService) -> None:
        user = _customer_user()
        slot = _future_slot()
        service = _active_service(slot.provider_id, slot.service_id)

        booking_service.time_slot_repo.get_by_id_for_update = AsyncMock(return_value=slot)
        booking_service.service_repo.get_by_id_with_relations = AsyncMock(return_value=service)
        booking_service.booking_repo.get_by_slot_id = AsyncMock(return_value=None)
        booking_service.booking_repo.generate_unique_booking_number = AsyncMock(return_value="BK-20260614-ABC123")
        booking_service.booking_repo.add = AsyncMock(side_effect=lambda entity: setattr(entity, "id", uuid.uuid4()))

        async def reload_booking(_booking_id: uuid.UUID):
            return _booking_entity(
                provider_id=slot.provider_id,
                customer_id=user.customer_profile.id,
                slot=slot,
            )

        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(side_effect=reload_booking)

        result = await booking_service.create_booking(
            user,
            CreateBookingRequest(slot_id=slot.id),
        )

        assert result.booking_status == BookingStatus.PENDING
        assert slot.status == SlotStatus.BOOKED.value

    @pytest.mark.asyncio
    async def test_duplicate_booking_prevention(self, booking_service: BookingService) -> None:
        user = _customer_user()
        slot = _future_slot()
        service = _active_service(slot.provider_id, slot.service_id)
        existing = _booking_entity(
            provider_id=slot.provider_id,
            customer_id=user.customer_profile.id,
            slot=slot,
        )

        booking_service.time_slot_repo.get_by_id_for_update = AsyncMock(return_value=slot)
        booking_service.service_repo.get_by_id_with_relations = AsyncMock(return_value=service)
        booking_service.booking_repo.get_by_slot_id = AsyncMock(return_value=existing)

        with pytest.raises(ConflictException, match="already booked"):
            await booking_service.create_booking(user, CreateBookingRequest(slot_id=slot.id))

    @pytest.mark.asyncio
    async def test_inactive_service_rejected(self, booking_service: BookingService) -> None:
        user = _customer_user()
        slot = _future_slot()
        service = _active_service(slot.provider_id, slot.service_id)
        service.is_active = False

        booking_service.time_slot_repo.get_by_id_for_update = AsyncMock(return_value=slot)
        booking_service.service_repo.get_by_id_with_relations = AsyncMock(return_value=service)
        booking_service.booking_repo.get_by_slot_id = AsyncMock(return_value=None)

        with pytest.raises(BadRequestException, match="inactive service"):
            await booking_service.create_booking(user, CreateBookingRequest(slot_id=slot.id))


class TestProviderApproval:
    @pytest.mark.asyncio
    async def test_provider_approves_pending_booking(self, booking_service: BookingService) -> None:
        slot = _future_slot()
        provider_id = slot.provider_id
        user = _provider_user(provider_id)
        booking = _booking_entity(
            provider_id=provider_id,
            customer_id=uuid.uuid4(),
            slot=slot,
            status=BookingStatus.PENDING,
        )

        booking_service.booking_repo.get_by_id_for_update = AsyncMock(return_value=booking)
        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)

        result = await booking_service.approve_booking(user, booking.id)

        assert result.booking_status == BookingStatus.CONFIRMED
        assert booking.service.total_bookings == 1

    @pytest.mark.asyncio
    async def test_invalid_state_transition_on_approve(self, booking_service: BookingService) -> None:
        slot = _future_slot()
        provider_id = slot.provider_id
        user = _provider_user(provider_id)
        booking = _booking_entity(
            provider_id=provider_id,
            customer_id=uuid.uuid4(),
            slot=slot,
            status=BookingStatus.CONFIRMED,
        )

        booking_service.booking_repo.get_by_id_for_update = AsyncMock(return_value=booking)
        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)

        with pytest.raises(BadRequestException, match="Only pending bookings"):
            await booking_service.approve_booking(user, booking.id)


class TestCancellation:
    @pytest.mark.asyncio
    async def test_customer_cancellation_before_deadline(self, booking_service: BookingService) -> None:
        slot = _future_slot(
            start_datetime=datetime.now(UTC) + timedelta(hours=5),
            end_datetime=datetime.now(UTC) + timedelta(hours=6),
        )
        customer_id = uuid.uuid4()
        user = _customer_user(customer_id)
        booking = _booking_entity(
            provider_id=slot.provider_id,
            customer_id=customer_id,
            slot=slot,
            status=BookingStatus.CONFIRMED,
        )

        booking_service.booking_repo.get_by_id_for_update = AsyncMock(return_value=booking)
        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)

        with patch("app.services.booking_service.settings") as mock_settings:
            mock_settings.booking_cancellation_deadline_hours = 2
            result = await booking_service.cancel_booking(
                user,
                booking.id,
                CancelBookingRequest(reason="Schedule conflict"),
            )

        assert result.booking_status == BookingStatus.CANCELLED
        booking_service.scheduling_service.release_slot_for_cancelled_booking.assert_awaited_once_with(slot.id)

    @pytest.mark.asyncio
    async def test_customer_cancellation_after_deadline_rejected(
        self,
        booking_service: BookingService,
    ) -> None:
        slot = _future_slot(
            start_datetime=datetime.now(UTC) + timedelta(minutes=30),
            end_datetime=datetime.now(UTC) + timedelta(hours=1, minutes=30),
        )
        customer_id = uuid.uuid4()
        user = _customer_user(customer_id)
        booking = _booking_entity(
            provider_id=slot.provider_id,
            customer_id=customer_id,
            slot=slot,
            status=BookingStatus.CONFIRMED,
        )

        booking_service.booking_repo.get_by_id_for_update = AsyncMock(return_value=booking)
        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)

        with patch("app.services.booking_service.settings") as mock_settings:
            mock_settings.booking_cancellation_deadline_hours = 2
            with pytest.raises(BadRequestException, match="Cancellation is only allowed"):
                await booking_service.cancel_booking(
                    user,
                    booking.id,
                    CancelBookingRequest(reason="Too late"),
                )

    @pytest.mark.asyncio
    async def test_complete_before_slot_end_rejected(self, booking_service: BookingService) -> None:
        slot = _future_slot()
        provider_id = slot.provider_id
        user = _provider_user(provider_id)
        booking = _booking_entity(
            provider_id=provider_id,
            customer_id=uuid.uuid4(),
            slot=slot,
            status=BookingStatus.CONFIRMED,
        )

        booking_service.booking_repo.get_by_id_for_update = AsyncMock(return_value=booking)
        booking_service.booking_repo.get_by_id_with_relations = AsyncMock(return_value=booking)

        with pytest.raises(BadRequestException, match="after the slot end time"):
            await booking_service.complete_booking(user, booking.id)


class TestAccessControl:
    @pytest.mark.asyncio
    async def test_non_customer_cannot_create_booking(self, booking_service: BookingService) -> None:
        user = _provider_user(uuid.uuid4())
        slot = _future_slot()

        with pytest.raises(ForbiddenException, match="Only customers"):
            await booking_service.create_booking(user, CreateBookingRequest(slot_id=slot.id))
