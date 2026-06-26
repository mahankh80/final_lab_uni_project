from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import Response

from app.services.report_service import ReportService
from app.utils.dependencies import AdminUser, CurrentUser, DbSession

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/bookings/{booking_id}/customer.pdf")
async def customer_booking_report_pdf(
    booking_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> Response:
    service = ReportService(session)
    content = await service.generate_customer_booking_report(current_user, booking_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="booking-{booking_id}.pdf"'},
    )


@router.get("/bookings/{booking_id}/provider.pdf")
async def provider_booking_report_pdf(
    booking_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> Response:
    service = ReportService(session)
    content = await service.generate_provider_booking_report(current_user, booking_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="provider-booking-{booking_id}.pdf"'},
    )


@router.get("/admin/statistics.pdf")
async def admin_statistics_report_pdf(
    session: DbSession,
    current_user: AdminUser,
) -> Response:
    service = ReportService(session)
    content = await service.generate_admin_stats_report(current_user)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="admin-statistics.pdf"'},
    )


@router.get("/payments/{payment_id}/receipt.pdf")
async def payment_receipt_pdf(
    payment_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> Response:
    service = ReportService(session)
    content = await service.generate_payment_receipt_pdf(current_user, payment_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="receipt-{payment_id}.pdf"'},
    )
