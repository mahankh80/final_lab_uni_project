from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.scheduling import (
    AvailableSlotsQuery,
    CalendarQuery,
    CalendarResponse,
    ScheduleListResponse,
    TimeSlotResponse,
)
from app.services.scheduling_service import SchedulingService
from app.utils.dependencies import DbSession, OptionalUser

router = APIRouter(tags=["Scheduling"])


@router.get(
    "/services/{service_id}/available-slots",
    response_model=ApiResponse[PaginatedResponse[TimeSlotResponse] | TimeSlotResponse | None],
    summary="Browse available booking slots for a service",
)
async def get_service_available_slots(
    service_id: UUID,
    session: DbSession,
    query: AvailableSlotsQuery = Depends(),
) -> ApiResponse[PaginatedResponse[TimeSlotResponse] | TimeSlotResponse | None]:
    scheduling = SchedulingService(session)
    result = await scheduling.get_service_available_slots(
        service_id,
        start_date=query.start_date,
        end_date=query.end_date,
        next_only=query.next_only,
        page=query.page,
        size=query.size,
    )
    return ApiResponse(data=result)


@router.get(
    "/providers/{provider_id}/calendar",
    response_model=ApiResponse[CalendarResponse],
    summary="View a provider's slot calendar",
)
async def get_provider_calendar(
    provider_id: UUID,
    session: DbSession,
    current_user: OptionalUser,
    query: CalendarQuery = Depends(),
) -> ApiResponse[CalendarResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.get_provider_calendar(current_user, provider_id, query)
    return ApiResponse(data=result)
