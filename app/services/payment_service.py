from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    BookingStatus,
    NotificationType,
    PaymentMethod,
    PaymentRecordStatus,
    PaymentStatus,
    UserRole,
)
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.payment import Payment
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.payment_repository import PaymentRepository
from app.schemas.common import PaginatedResponse
from app.schemas.payment import CreatePaymentRequest, PaymentListQuery, PaymentReceiptResponse, PaymentResponse
from app.services.notification_service import NotificationService


class PaymentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.payment_repo = PaymentRepository(session)
        self.booking_repo = BookingRepository(session)
        self.notification_service = NotificationService(session)

    async def create_payment(self, user: User, data: CreatePaymentRequest) -> PaymentResponse:
        self._ensure_customer(user)
        customer = user.customer_profile
        if customer is None:
            raise ForbiddenException(message="Customer profile is required.")

        booking = await self.booking_repo.get_by_id_with_relations(data.booking_id)
        if booking is None:
            raise NotFoundException(message="Booking not found.")

        if booking.customer_id != customer.id:
            raise ForbiddenException(message="You can only pay for your own bookings.")

        if booking.status not in {BookingStatus.CONFIRMED, BookingStatus.COMPLETED}:
            raise BadRequestException(message="Payment is only allowed for confirmed or completed bookings.")

        existing = await self.payment_repo.get_by_booking_id(booking.id)
        if existing is not None and existing.status == PaymentRecordStatus.COMPLETED.value:
            raise ConflictException(message="This booking has already been paid.")

        if existing is not None:
            payment = existing
            payment.payment_method = data.payment_method.value
            payment.notes = data.notes
        else:
            payment = Payment(
                booking_id=booking.id,
                customer_id=customer.id,
                amount=booking.booking_price,
                currency="USD",
                payment_method=data.payment_method.value,
                status=PaymentRecordStatus.PENDING.value,
                notes=data.notes,
            )
            await self.payment_repo.add(payment)

        payment.status = PaymentRecordStatus.COMPLETED.value
        payment.transaction_ref = f"TXN-{uuid4().hex[:12].upper()}"
        payment.paid_at = datetime.now(UTC)
        booking.payment_status = PaymentStatus.PAID.value
        await self.session.flush()

        loaded = await self.payment_repo.get_by_id_with_booking(payment.id)
        if loaded is None:
            raise BadRequestException(message="Failed to process payment.")

        provider_user_id = booking.provider.user_id
        await self.notification_service.notify_user(
            user_id=provider_user_id,
            title="پرداخت جدید",
            message=f"پرداخت رزرو {booking.booking_number} با موفقیت انجام شد.",
            notification_type=NotificationType.PAYMENT,
            payload={"booking_id": str(booking.id), "payment_id": str(payment.id)},
        )
        await self.notification_service.notify_user(
            user_id=booking.customer.user_id,
            title="پرداخت موفق",
            message=f"پرداخت رزرو {booking.booking_number} با موفقیت انجام شد.",
            notification_type=NotificationType.PAYMENT,
            payload={"booking_id": str(booking.id), "payment_id": str(payment.id)},
        )

        return self.build_response(loaded)

    async def get_payment_receipt(self, user: User, payment_id: UUID) -> PaymentReceiptResponse:
        payment = await self.payment_repo.get_by_id_with_booking(payment_id)
        if payment is None:
            raise NotFoundException(message="Payment not found.")

        booking = await self.booking_repo.get_by_id_with_relations(payment.booking_id)
        if booking is None:
            raise NotFoundException(message="Booking not found.")

        is_admin = UserRole.ADMIN.value in user.role_names
        is_owner = (
            user.customer_profile is not None and payment.customer_id == user.customer_profile.id
        )
        if not is_admin and not is_owner:
            raise ForbiddenException(message="You do not have permission to view this payment.")

        base = self.build_response(payment)
        return PaymentReceiptResponse(
            **base.model_dump(),
            service_title=booking.service.title,
            customer_name=booking.customer.display_name,
            provider_name=booking.provider.display_name,
            slot_start=booking.slot.start_datetime,
            slot_end=booking.slot.end_datetime,
        )

    async def list_my_payments(
        self,
        user: User,
        query: PaymentListQuery,
    ) -> PaginatedResponse[PaymentResponse]:
        self._ensure_customer(user)
        customer = user.customer_profile
        if customer is None:
            raise ForbiddenException(message="Customer profile is required.")

        offset = (query.page - 1) * query.size
        payments, total = await self.payment_repo.list_by_customer(
            customer.id,
            status=query.status,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(payment) for payment in payments],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def list_admin_payments(
        self,
        query: PaymentListQuery,
    ) -> PaginatedResponse[PaymentResponse]:
        offset = (query.page - 1) * query.size
        payments, total = await self.payment_repo.list_all(
            status=query.status,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(payment) for payment in payments],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    @staticmethod
    def build_response(payment: Payment) -> PaymentResponse:
        return PaymentResponse(
            id=payment.id,
            booking_id=payment.booking_id,
            booking_number=payment.booking.booking_number,
            customer_id=payment.customer_id,
            amount=payment.amount,
            currency=payment.currency,
            payment_method=PaymentMethod(payment.payment_method),
            transaction_ref=payment.transaction_ref,
            status=PaymentRecordStatus(payment.status),
            paid_at=payment.paid_at,
            notes=payment.notes,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
        )

    @staticmethod
    def _ensure_customer(user: User) -> None:
        if UserRole.CUSTOMER.value not in user.role_names:
            raise ForbiddenException(message="Customer access is required.")
