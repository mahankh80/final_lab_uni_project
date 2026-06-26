from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.booking import (
    BookingListQuery,
    BookingResponse,
    RejectBookingRequest,
)
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services.booking_service import BookingService
from app.utils.dependencies import DbSession, ProviderUser

router = APIRouter(prefix="/provider/bookings", tags=["Provider Bookings"])


@router.get(
    "",
    response_model=ApiResponse[PaginatedResponse[BookingResponse]],
    summary="List bookings for the authenticated provider",
)
async def list_provider_bookings(
    session: DbSession,
    current_user: ProviderUser,
    query: BookingListQuery = Depends(),
) -> ApiResponse[PaginatedResponse[BookingResponse]]:
    booking_service = BookingService(session)
    result = await booking_service.list_provider_bookings(current_user, query)
    return ApiResponse(data=result)


@router.patch(
    "/{booking_id}/approve",
    response_model=ApiResponse[BookingResponse],
    summary="Approve a pending booking",
)
async def approve_booking(
    booking_id: UUID,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.approve_booking(current_user, booking_id)
    return ApiResponse(message="Booking approved successfully.", data=result)


@router.patch(
    "/{booking_id}/reject",
    response_model=ApiResponse[BookingResponse],
    summary="Reject a pending booking",
)
async def reject_booking(
    booking_id: UUID,
    data: RejectBookingRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.reject_booking(current_user, booking_id, data)
    return ApiResponse(message="Booking rejected successfully.", data=result)


@router.patch(
    "/{booking_id}/complete",
    response_model=ApiResponse[BookingResponse],
    summary="Mark a confirmed booking as completed",
)
async def complete_booking(
    booking_id: UUID,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.complete_booking(current_user, booking_id)
    return ApiResponse(message="Booking marked as completed.", data=result)
