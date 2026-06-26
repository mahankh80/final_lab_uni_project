from io import BytesIO
from uuid import UUID

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRole
from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.payment_repository import PaymentRepository
from app.services.booking_service import BookingService
from app.services.dashboard_service import DashboardService
from app.services.payment_service import PaymentService


class ReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.booking_repo = BookingRepository(session)
        self.payment_repo = PaymentRepository(session)
        self.booking_service = BookingService(session)
        self.payment_service = PaymentService(session)
        self.dashboard_service = DashboardService(session)

    async def generate_customer_booking_report(self, user: User, booking_id: UUID) -> bytes:
        booking = await self.booking_service.get_booking(user, booking_id)
        lines = [
            "Customer Booking Report",
            f"Booking Number: {booking.booking_number}",
            f"Status: {booking.booking_status}",
            f"Payment Status: {booking.payment_status}",
            f"Service: {booking.service.title}",
            f"Provider: {booking.provider.display_name}",
            f"Price: {booking.booking_price}",
            f"Slot Start: {booking.slot.start_datetime}",
            f"Slot End: {booking.slot.end_datetime}",
        ]
        return self._build_pdf("Customer Booking Report", lines)

    async def generate_provider_booking_report(self, user: User, booking_id: UUID) -> bytes:
        booking_response = await self.booking_service.get_booking(user, booking_id)
        if UserRole.PROVIDER.value in user.role_names and user.provider_profile:
            if booking_response.provider.id != user.provider_profile.id:
                raise ForbiddenException(message="You can only export your own bookings.")
        lines = [
            "Provider Booking Report",
            f"Booking Number: {booking_response.booking_number}",
            f"Customer: {booking_response.customer.display_name}",
            f"Service: {booking_response.service.title}",
            f"Status: {booking_response.booking_status}",
            f"Price: {booking_response.booking_price}",
            f"Slot Start: {booking_response.slot.start_datetime}",
        ]
        return self._build_pdf("Provider Booking Report", lines)

    async def generate_admin_stats_report(self, user: User) -> bytes:
        if UserRole.ADMIN.value not in user.role_names:
            raise ForbiddenException(message="Administrator privileges required.")
        stats = await self.dashboard_service.get_admin_stats()
        lines = [
            "Admin Statistics Report",
            f"Total Users: {stats.total_users}",
            f"Total Services: {stats.total_services}",
            f"Active Services: {stats.active_services}",
            f"Inactive Services: {stats.inactive_services}",
            f"Total Bookings: {stats.total_bookings}",
            f"Total Revenue: {stats.total_revenue}",
            f"Total Payments: {stats.total_payments}",
        ]
        for item in stats.users_by_role:
            lines.append(f"Users ({item.role}): {item.count}")
        for item in stats.bookings_by_status:
            lines.append(f"Bookings ({item.status}): {item.count}")
        return self._build_pdf("Admin Statistics Report", lines)

    async def generate_payment_receipt_pdf(self, user: User, payment_id: UUID) -> bytes:
        receipt = await self.payment_service.get_payment_receipt(user, payment_id)
        lines = [
            "Payment Receipt",
            f"Transaction Ref: {receipt.transaction_ref}",
            f"Booking Number: {receipt.booking_number}",
            f"Customer: {receipt.customer_name}",
            f"Provider: {receipt.provider_name}",
            f"Service: {receipt.service_title}",
            f"Amount: {receipt.amount} {receipt.currency}",
            f"Method: {receipt.payment_method.value}",
            f"Paid At: {receipt.paid_at}",
            f"Slot: {receipt.slot_start} - {receipt.slot_end}",
        ]
        return self._build_pdf("Payment Receipt", lines)

    @staticmethod
    def _build_pdf(title: str, lines: list[str]) -> bytes:
        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 2 * cm
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(2 * cm, y, title)
        y -= 1.5 * cm
        pdf.setFont("Helvetica", 11)
        for line in lines[1:]:
            pdf.drawString(2 * cm, y, str(line))
            y -= 0.8 * cm
            if y < 2 * cm:
                pdf.showPage()
                pdf.setFont("Helvetica", 11)
                y = height - 2 * cm
        pdf.save()
        buffer.seek(0)
        return buffer.getvalue()
