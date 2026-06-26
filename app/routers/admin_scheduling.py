from uuid import UUID

from fastapi import APIRouter, Depends

from app.schemas.common import ApiResponse
from app.schemas.scheduling import (
    CalendarQuery,
    CalendarResponse,
    ScheduleListResponse,
    WorkingDayResponse,
)
from app.services.scheduling_service import SchedulingService
from app.utils.dependencies import AdminUser, DbSession

router = APIRouter(prefix="/admin", tags=["Admin Scheduling"])


@router.get(
    "/providers/{provider_id}/schedule",
    response_model=ApiResponse[ScheduleListResponse],
    summary="View any provider's working schedule",
)
async def admin_view_provider_schedule(
    provider_id: UUID,
    session: DbSession,
    current_user: AdminUser,
) -> ApiResponse[ScheduleListResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.list_provider_schedule(current_user, provider_id)
    return ApiResponse(data=result)


@router.get(
    "/providers/{provider_id}/calendar",
    response_model=ApiResponse[CalendarResponse],
    summary="View any provider's generated slots",
)
async def admin_view_provider_calendar(
    provider_id: UUID,
    session: DbSession,
    current_user: AdminUser,
    query: CalendarQuery = Depends(),
) -> ApiResponse[CalendarResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.get_provider_calendar(current_user, provider_id, query)
    return ApiResponse(data=result)


@router.patch(
    "/provider/schedule/{schedule_id}/deactivate",
    response_model=ApiResponse[WorkingDayResponse],
    summary="Deactivate an abusive or invalid provider schedule",
)
async def admin_deactivate_schedule(
    schedule_id: UUID,
    session: DbSession,
    current_user: AdminUser,
) -> ApiResponse[WorkingDayResponse]:
    scheduling = SchedulingService(session)
    result = await scheduling.deactivate_schedule(current_user, schedule_id)
    return ApiResponse(message="Schedule deactivated successfully.", data=result)
