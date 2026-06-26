from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.booking import BookingListQuery, BookingResponse, CancelBookingRequest
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services.booking_service import BookingService
from app.utils.dependencies import AdminUser, DbSession

router = APIRouter(prefix="/admin/bookings", tags=["Admin Bookings"])


@router.get(
    "",
    response_model=ApiResponse[PaginatedResponse[BookingResponse]],
    summary="List all bookings with filters (Admin only)",
)
async def list_admin_bookings(
    session: DbSession,
    current_user: AdminUser,
    query: BookingListQuery = Depends(),
) -> ApiResponse[PaginatedResponse[BookingResponse]]:
    booking_service = BookingService(session)
    result = await booking_service.list_admin_bookings(current_user, query)
    return ApiResponse(data=result)


@router.patch(
    "/{booking_id}/force-cancel",
    response_model=ApiResponse[BookingResponse],
    summary="Force cancel a booking (Admin only)",
)
async def force_cancel_booking(
    booking_id: UUID,
    data: CancelBookingRequest,
    session: DbSession,
    current_user: AdminUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.force_cancel_booking(current_user, booking_id, data)
    return ApiResponse(message="Booking force-cancelled successfully.", data=result)
