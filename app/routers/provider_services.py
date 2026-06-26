from fastapi import APIRouter, Depends

from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.service import ServiceDetailResponse, ServiceListQuery
from app.services.service_management_service import ServiceManagementService
from app.utils.dependencies import DbSession, ProviderUser

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get(
    "/me/services",
    response_model=ApiResponse[PaginatedResponse[ServiceDetailResponse]],
    summary="List services owned by the authenticated provider",
)
async def list_my_services(
    session: DbSession,
    current_user: ProviderUser,
    query: ServiceListQuery = Depends(),
) -> ApiResponse[PaginatedResponse[ServiceDetailResponse]]:
    service = ServiceManagementService(session)
    result = await service.list_my_services(current_user, query)
    return ApiResponse(data=result)
