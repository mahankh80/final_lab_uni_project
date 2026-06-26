from uuid import UUID

from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.schemas.service import ServiceDetailResponse
from app.services.service_management_service import ServiceManagementService
from app.utils.dependencies import AdminUser, DbSession

router = APIRouter(prefix="/admin/services", tags=["Admin - Services"])


@router.patch(
    "/{service_id}/activate",
    response_model=ApiResponse[ServiceDetailResponse],
    summary="Activate a service (Admin only)",
)
async def activate_service(
    service_id: UUID,
    session: DbSession,
    current_user: AdminUser,
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.activate_service(current_user, service_id)
    return ApiResponse(message="Service activated successfully.", data=result)


@router.patch(
    "/{service_id}/deactivate",
    response_model=ApiResponse[ServiceDetailResponse],
    summary="Deactivate a service (Admin only)",
)
async def deactivate_service(
    service_id: UUID,
    session: DbSession,
    current_user: AdminUser,
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.deactivate_service(current_user, service_id)
    return ApiResponse(message="Service deactivated successfully.", data=result)
