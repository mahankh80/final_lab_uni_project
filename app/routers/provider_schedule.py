from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.schemas.common import ApiResponse, MessageResponse
from app.schemas.scheduling import (
    CalendarQuery,
    CalendarResponse,
    CreateScheduleRequest,
    GenerateSlotsRequest,
    GenerateSlotsResponse,
    ScheduleListResponse,
    TimeSlotResponse,
    UpdateScheduleRequest,
    WorkingDayResponse,
)
from app.services.scheduling_service import SchedulingService
from app.utils.dependencies import CurrentUser, DbSession, ProviderUser

router = APIRouter(prefix="/provider", tags=["Provider Scheduling"])


@router.get(
    "/schedule",
    response_model=ApiResponse[ScheduleListResponse],
    summary="View the authenticated provider's working schedule",
)
async def get_my_schedule(
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[ScheduleListResponse]:
    scheduling = SchedulingService(session)
    provider = current_user.provider_profile
    if provider is None:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(message="Provider profile is not configured.")
    result = await scheduling.list_provider_schedule(current_user, provider.id)
    return ApiResponse(data=result)


@router.post(
    "/schedule",
    response_model=ApiResponse[WorkingDayResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a working day schedule",
)
async def create_schedule(
    data: CreateScheduleRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[WorkingDayResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.create_schedule(current_user, data)
    return ApiResponse(message="Working schedule created successfully.", data=result)


@router.put(
    "/schedule/{schedule_id}",
    response_model=ApiResponse[WorkingDayResponse],
    summary="Update a working day schedule",
)
async def update_schedule(
    schedule_id: UUID,
    data: UpdateScheduleRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[WorkingDayResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.update_schedule(current_user, schedule_id, data)
    return ApiResponse(message="Working schedule updated successfully.", data=result)


@router.delete(
    "/schedule/{schedule_id}",
    response_model=ApiResponse[MessageResponse],
    summary="Delete a working day schedule",
)
async def delete_schedule(
    schedule_id: UUID,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[MessageResponse]:
    scheduling = SchedulingService(session)
    await scheduling.delete_schedule(current_user, schedule_id)
    return ApiResponse(
        message="Working schedule deleted successfully.",
        data=MessageResponse(message="Schedule removed."),
    )


@router.post(
    "/generate-slots",
    response_model=ApiResponse[GenerateSlotsResponse],
    summary="Generate time slots from working schedule",
)
async def generate_slots(
    data: GenerateSlotsRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[GenerateSlotsResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.generate_slots(current_user, data)
    return ApiResponse(message="Slot generation completed.", data=result)


@router.get(
    "/calendar",
    response_model=ApiResponse[CalendarResponse],
    summary="View the authenticated provider's slot calendar",
)
async def get_my_calendar(
    session: DbSession,
    current_user: ProviderUser,
    query: CalendarQuery = Depends(),
) -> ApiResponse[CalendarResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.get_my_calendar(current_user, query)
    return ApiResponse(data=result)


@router.patch(
    "/slots/{slot_id}/activate",
    response_model=ApiResponse[TimeSlotResponse],
    summary="Activate a blocked or inactive slot",
)
async def activate_slot(
    slot_id: UUID,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[TimeSlotResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.activate_slot(current_user, slot_id)
    return ApiResponse(message="Slot activated successfully.", data=result)


@router.patch(
    "/slots/{slot_id}/deactivate",
    response_model=ApiResponse[TimeSlotResponse],
    summary="Deactivate an available slot",
)
async def deactivate_slot(
    slot_id: UUID,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[TimeSlotResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.deactivate_slot(current_user, slot_id)
    return ApiResponse(message="Slot deactivated successfully.", data=result)
