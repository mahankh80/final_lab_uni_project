from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.schemas.booking import (
    BookingListQuery,
    BookingResponse,
    CancelBookingRequest,
    CreateBookingRequest,
)
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services.booking_service import BookingService
from app.utils.dependencies import CurrentUser, CustomerUser, DbSession

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post(
    "",
    response_model=ApiResponse[BookingResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a booking for an available slot (Customer only)",
)
async def create_booking(
    data: CreateBookingRequest,
    session: DbSession,
    current_user: CustomerUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.create_booking(current_user, data)
    return ApiResponse(message="Booking created successfully.", data=result)


@router.get(
    "/me",
    response_model=ApiResponse[PaginatedResponse[BookingResponse]],
    summary="List the authenticated customer's bookings",
)
async def list_my_bookings(
    session: DbSession,
    current_user: CustomerUser,
    query: BookingListQuery = Depends(),
) -> ApiResponse[PaginatedResponse[BookingResponse]]:
    booking_service = BookingService(session)
    result = await booking_service.list_my_bookings(current_user, query)
    return ApiResponse(data=result)


@router.get(
    "/{booking_id}",
    response_model=ApiResponse[BookingResponse],
    summary="Get booking details",
)
async def get_booking(
    booking_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.get_booking(current_user, booking_id)
    return ApiResponse(data=result)


@router.patch(
    "/{booking_id}/cancel",
    response_model=ApiResponse[BookingResponse],
    summary="Cancel a booking",
)
async def cancel_booking(
    booking_id: UUID,
    data: CancelBookingRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[BookingResponse]:
    booking_service = BookingService(session)
    result = await booking_service.cancel_booking(current_user, booking_id, data)
    return ApiResponse(message="Booking cancelled successfully.", data=result)
