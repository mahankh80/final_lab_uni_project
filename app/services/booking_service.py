from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import BookingSortOption, BookingStatus, NotificationType, PaymentStatus, SlotStatus, UserRole
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.models.user import User
from app.repositories.booking_repository import BookingRepository, BookingSearchFilters
from app.repositories.service_repository import ServiceRepository
from app.repositories.time_slot_repository import TimeSlotRepository
from app.schemas.booking import (
    BookingListQuery,
    BookingResponse,
    CancelBookingRequest,
    CreateBookingRequest,
    CustomerSummary,
    ProviderSummary,
    RejectBookingRequest,
    ServiceSummary,
    SlotSummary,
)
from app.schemas.common import PaginatedResponse
from app.services.notification_service import NotificationService
from app.services.scheduling_service import SchedulingService

settings = get_settings()


class BookingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.booking_repo = BookingRepository(session)
        self.time_slot_repo = TimeSlotRepository(session)
        self.service_repo = ServiceRepository(session)
        self.scheduling_service = SchedulingService(session)
        self.notification_service = NotificationService(session)

    async def create_booking(self, user: User, data: CreateBookingRequest) -> BookingResponse:
        self._ensure_customer(user)
        customer = self._require_customer_profile(user)

        await self.scheduling_service._expire_stale_slots()

        slot = await self.time_slot_repo.get_by_id_for_update(data.slot_id)
        if slot is None:
            raise NotFoundException(message="Time slot not found.")

        self._validate_slot_for_booking(slot)

        service = await self._get_active_service(slot.service_id)
        self._validate_service_slot_alignment(service, slot)

        provider = service.provider
        self._validate_provider_active(provider)

        existing = await self.booking_repo.get_by_slot_id(slot.id)
        if existing is not None:
            raise ConflictException(
                message="This slot is already booked.",
                details={"slot_id": str(slot.id)},
            )

        booking_number = await self.booking_repo.generate_unique_booking_number()
        booking = Booking(
            booking_number=booking_number,
            customer_id=customer.id,
            provider_id=provider.id,
            service_id=service.id,
            slot_id=slot.id,
            booking_status=BookingStatus.PENDING.value,
            payment_status=PaymentStatus.UNPAID.value,
            booking_price=service.price,
            notes=data.notes,
        )
        slot.mark_booked()
        await self.booking_repo.add(booking)

        loaded = await self.booking_repo.get_by_id_with_relations(booking.id)
        if loaded is None:
            raise BadRequestException(message="Failed to create booking.")

        await self._notify_booking_event(
            booking=loaded,
            title="رزرو جدید",
            message=f"رزرو {loaded.booking_number} ثبت شد و در انتظار تأیید است.",
            notify_provider=True,
            notify_customer=True,
        )
        return self.build_response(loaded)

    async def get_booking(self, user: User, booking_id: UUID) -> BookingResponse:
        booking = await self._get_booking_or_404(booking_id)
        self._ensure_can_view(user, booking)
        return self.build_response(booking)

    async def list_my_bookings(
        self,
        user: User,
        query: BookingListQuery,
    ) -> PaginatedResponse[BookingResponse]:
        self._ensure_customer(user)
        customer = self._require_customer_profile(user)
        customer_query = query.model_copy(update={"customer_id": customer.id})
        return await self._list_bookings(user, customer_query)

    async def list_provider_bookings(
        self,
        user: User,
        query: BookingListQuery,
    ) -> PaginatedResponse[BookingResponse]:
        provider = self._require_provider(user)
        provider_query = query.model_copy(update={"provider_id": provider.id})
        return await self._list_bookings(user, provider_query)

    async def list_admin_bookings(
        self,
        user: User,
        query: BookingListQuery,
    ) -> PaginatedResponse[BookingResponse]:
        self._ensure_admin(user)
        return await self._list_bookings(user, query)

    async def cancel_booking(
        self,
        user: User,
        booking_id: UUID,
        data: CancelBookingRequest,
    ) -> BookingResponse:
        booking = await self._get_booking_or_404(booking_id, for_update=True)
        self._ensure_can_cancel(user, booking)
        self._validate_cancellation_allowed(user, booking)

        if booking.status not in {BookingStatus.PENDING, BookingStatus.CONFIRMED}:
            raise BadRequestException(
                message=f"Bookings in '{booking.status.value}' status cannot be cancelled.",
            )

        self._transition_booking(booking, BookingStatus.CANCELLED)
        booking.cancelled_at = datetime.now(UTC)
        booking.cancellation_reason = data.reason
        await self.scheduling_service.release_slot_for_cancelled_booking(booking.slot_id)
        await self.session.flush()

        loaded = await self.booking_repo.get_by_id_with_relations(booking.id)
        if loaded is None:
            raise NotFoundException(message="Booking not found.")
        await self._notify_booking_event(
            booking=loaded,
            title="لغو رزرو",
            message=f"رزرو {loaded.booking_number} لغو شد.",
            notify_provider=True,
            notify_customer=True,
        )
        return self.build_response(loaded)

    async def force_cancel_booking(
        self,
        user: User,
        booking_id: UUID,
        data: CancelBookingRequest,
    ) -> BookingResponse:
        self._ensure_admin(user)
        return await self.cancel_booking(user, booking_id, data)

    async def approve_booking(self, user: User, booking_id: UUID) -> BookingResponse:
        booking = await self._get_booking_or_404(booking_id, for_update=True)
        self._ensure_provider_owns_booking(user, booking)

        if booking.status != BookingStatus.PENDING:
            raise BadRequestException(message="Only pending bookings can be approved.")

        self._transition_booking(booking, BookingStatus.CONFIRMED)
        booking.service.total_bookings += 1
        await self.session.flush()

        loaded = await self.booking_repo.get_by_id_with_relations(booking.id)
        if loaded is None:
            raise NotFoundException(message="Booking not found.")
        await self._notify_booking_event(
            booking=loaded,
            title="تأیید رزرو",
            message=f"رزرو {loaded.booking_number} تأیید شد.",
            notify_customer=True,
        )
        return self.build_response(loaded)

    async def reject_booking(
        self,
        user: User,
        booking_id: UUID,
        data: RejectBookingRequest,
    ) -> BookingResponse:
        booking = await self._get_booking_or_404(booking_id, for_update=True)
        self._ensure_provider_owns_booking(user, booking)

        if booking.status != BookingStatus.PENDING:
            raise BadRequestException(message="Only pending bookings can be rejected.")

        self._transition_booking(booking, BookingStatus.REJECTED)
        booking.cancelled_at = datetime.now(UTC)
        booking.cancellation_reason = data.reason
        await self.scheduling_service.release_slot_for_cancelled_booking(booking.slot_id)
        await self.session.flush()

        loaded = await self.booking_repo.get_by_id_with_relations(booking.id)
        if loaded is None:
            raise NotFoundException(message="Booking not found.")
        await self._notify_booking_event(
            booking=loaded,
            title="رد رزرو",
            message=f"رزرو {loaded.booking_number} رد شد.",
            notify_customer=True,
        )
        return self.build_response(loaded)

    async def complete_booking(self, user: User, booking_id: UUID) -> BookingResponse:
        booking = await self._get_booking_or_404(booking_id, for_update=True)
        self._ensure_provider_owns_booking(user, booking)

        if booking.status != BookingStatus.CONFIRMED:
            raise BadRequestException(message="Only confirmed bookings can be completed.")

        now = datetime.now(UTC)
        if booking.slot.end_datetime > now:
            raise BadRequestException(
                message="Booking can only be marked completed after the slot end time.",
                details={"slot_end": booking.slot.end_datetime.isoformat()},
            )

        self._transition_booking(booking, BookingStatus.COMPLETED)
        await self.session.flush()

        loaded = await self.booking_repo.get_by_id_with_relations(booking.id)
        if loaded is None:
            raise NotFoundException(message="Booking not found.")
        await self._notify_booking_event(
            booking=loaded,
            title="تکمیل رزرو",
            message=f"رزرو {loaded.booking_number} تکمیل شد.",
            notify_customer=True,
        )
        return self.build_response(loaded)

    async def _list_bookings(
        self,
        user: User,
        query: BookingListQuery,
    ) -> PaginatedResponse[BookingResponse]:
        start_dt, end_dt = self._date_range_to_utc(query.start_date, query.end_date)
        filters = BookingSearchFilters(
            customer_id=query.customer_id,
            provider_id=query.provider_id,
            service_id=query.service_id,
            booking_status=query.booking_status,
            payment_status=query.payment_status,
            start_date=start_dt,
            end_date=end_dt,
        )
        offset = (query.page - 1) * query.size
        bookings, total = await self.booking_repo.search(
            filters,
            sort_by=query.sort_by,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(booking) for booking in bookings],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def _get_booking_or_404(self, booking_id: UUID, *, for_update: bool = False) -> Booking:
        if for_update:
            booking = await self.booking_repo.get_by_id_for_update(booking_id)
        else:
            booking = await self.booking_repo.get_by_id_with_relations(booking_id)
        if booking is None:
            raise NotFoundException(message="Booking not found.")
        return booking

    def _transition_booking(self, booking: Booking, target: BookingStatus) -> None:
        try:
            booking.transition_to(target)
        except ValueError as exc:
            raise ConflictException(message=str(exc)) from exc

    async def _get_active_service(self, service_id: UUID) -> Service:
        service = await self.service_repo.get_by_id_with_relations(service_id)
        if service is None or service.is_deleted:
            raise NotFoundException(message="Service not found.")
        if not service.is_active:
            raise BadRequestException(message="Cannot book an inactive service.")
        return service

    @staticmethod
    def _validate_slot_for_booking(slot: TimeSlot) -> None:
        now = datetime.now(UTC)

        if slot.end_datetime <= now:
            raise BadRequestException(message="Cannot book an expired slot.")

        if slot.start_datetime <= now:
            raise BadRequestException(message="Cannot book a slot that has already started.")

        if not slot.is_active:
            raise BadRequestException(message="Cannot book a deactivated slot.")

        if slot.status == SlotStatus.BLOCKED.value:
            raise BadRequestException(message="Cannot book a blocked slot.")

        if slot.status == SlotStatus.EXPIRED.value:
            raise BadRequestException(message="Cannot book an expired slot.")

        if slot.status == SlotStatus.BOOKED.value:
            raise ConflictException(message="This slot is already booked.")

        if slot.status != SlotStatus.AVAILABLE.value:
            raise BadRequestException(message="Slot is not available for booking.")

    @staticmethod
    def _validate_service_slot_alignment(service: Service, slot: TimeSlot) -> None:
        if slot.service_id != service.id:
            raise BadRequestException(message="Slot does not belong to the specified service.")
        if slot.provider_id != service.provider_id:
            raise BadRequestException(message="Slot provider does not match service provider.")
        if slot.duration_minutes != service.duration_minutes:
            raise BadRequestException(
                message="Slot duration does not match service duration.",
                details={
                    "slot_duration": slot.duration_minutes,
                    "service_duration": service.duration_minutes,
                },
            )

    async def _notify_booking_event(
        self,
        *,
        booking: Booking,
        title: str,
        message: str,
        notify_provider: bool = False,
        notify_customer: bool = False,
    ) -> None:
        payload = {"booking_id": str(booking.id), "booking_number": booking.booking_number}
        if notify_customer and booking.customer.user_id:
            await self.notification_service.notify_user(
                user_id=booking.customer.user_id,
                title=title,
                message=message,
                notification_type=NotificationType.BOOKING,
                payload=payload,
            )
        if notify_provider and booking.provider.user_id:
            await self.notification_service.notify_user(
                user_id=booking.provider.user_id,
                title=title,
                message=message,
                notification_type=NotificationType.BOOKING,
                payload=payload,
            )

    @staticmethod
    def _validate_provider_active(provider: ProviderProfile) -> None:
        if provider.is_deleted:
            raise BadRequestException(message="Cannot book with an inactive provider.")

    def _validate_cancellation_allowed(self, user: User, booking: Booking) -> None:
        now = datetime.now(UTC)
        slot_start = booking.slot.start_datetime

        if self._is_admin(user):
            return

        if self._is_provider_owner(user, booking):
            if now >= slot_start:
                raise BadRequestException(message="Provider cannot cancel after the service has started.")
            return

        if self._is_customer_owner(user, booking):
            deadline = slot_start - timedelta(hours=settings.booking_cancellation_deadline_hours)
            if now >= deadline:
                raise BadRequestException(
                    message=(
                        f"Cancellation is only allowed at least "
                        f"{settings.booking_cancellation_deadline_hours} hours before the slot start."
                    ),
                    details={"cancellation_deadline": deadline.isoformat()},
                )
            return

        raise ForbiddenException(message="You do not have permission to cancel this booking.")

    def _ensure_can_view(self, user: User, booking: Booking) -> None:
        if self._is_admin(user):
            return
        if self._is_customer_owner(user, booking) or self._is_provider_owner(user, booking):
            return
        raise ForbiddenException(message="You do not have permission to view this booking.")

    def _ensure_can_cancel(self, user: User, booking: Booking) -> None:
        if self._is_admin(user):
            return
        if self._is_customer_owner(user, booking) or self._is_provider_owner(user, booking):
            return
        raise ForbiddenException(message="You do not have permission to cancel this booking.")

    def _ensure_provider_owns_booking(self, user: User, booking: Booking) -> None:
        if self._is_admin(user):
            return
        provider = self._require_provider(user)
        if booking.provider_id != provider.id:
            raise ForbiddenException(message="You do not have permission to manage this booking.")

    @staticmethod
    def _ensure_customer(user: User) -> None:
        if UserRole.CUSTOMER.value not in user.role_names:
            raise ForbiddenException(message="Only customers can create bookings.")

    @staticmethod
    def _ensure_admin(user: User) -> None:
        if UserRole.ADMIN.value not in user.role_names:
            raise ForbiddenException(message="Administrator privileges required.")

    @staticmethod
    def _require_customer_profile(user: User) -> CustomerProfile:
        if user.customer_profile is None:
            raise BadRequestException(message="Customer profile is not configured.")
        return user.customer_profile

    @staticmethod
    def _require_provider(user: User) -> ProviderProfile:
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Only service providers can perform this action.")
        if user.provider_profile is None:
            raise BadRequestException(message="Provider profile is not configured.")
        return user.provider_profile

    @staticmethod
    def _is_admin(user: User) -> bool:
        return UserRole.ADMIN.value in user.role_names

    @staticmethod
    def _is_customer_owner(user: User, booking: Booking) -> bool:
        return (
            user.customer_profile is not None
            and booking.customer_id == user.customer_profile.id
        )

    @staticmethod
    def _is_provider_owner(user: User, booking: Booking) -> bool:
        return (
            user.provider_profile is not None
            and booking.provider_id == user.provider_profile.id
        )

    @staticmethod
    def _date_range_to_utc(
        start_date: date | None,
        end_date: date | None,
    ) -> tuple[datetime | None, datetime | None]:
        if start_date is None and end_date is None:
            return None, None
        start_dt = datetime.combine(start_date or date.min, datetime.min.time(), tzinfo=UTC)
        end_dt = datetime.combine(end_date or date.max, datetime.max.time().replace(microsecond=0), tzinfo=UTC)
        return start_dt, end_dt

    @staticmethod
    def build_response(booking: Booking) -> BookingResponse:
        return BookingResponse(
            id=booking.id,
            booking_number=booking.booking_number,
            customer_id=booking.customer_id,
            provider_id=booking.provider_id,
            service_id=booking.service_id,
            slot_id=booking.slot_id,
            booking_status=BookingStatus(booking.booking_status),
            payment_status=PaymentStatus(booking.payment_status),
            booking_price=float(booking.booking_price),
            notes=booking.notes,
            cancelled_at=booking.cancelled_at,
            cancellation_reason=booking.cancellation_reason,
            customer=CustomerSummary(
                id=booking.customer.id,
                display_name=booking.customer.display_name,
            ),
            provider=ProviderSummary(
                id=booking.provider.id,
                display_name=booking.provider.display_name,
            ),
            service=ServiceSummary(
                id=booking.service.id,
                title=booking.service.title,
                duration_minutes=booking.service.duration_minutes,
            ),
            slot=SlotSummary(
                id=booking.slot.id,
                start_datetime=booking.slot.start_datetime,
                end_datetime=booking.slot.end_datetime,
                duration_minutes=booking.slot.duration_minutes,
            ),
            created_at=booking.created_at,
            updated_at=booking.updated_at,
        )
