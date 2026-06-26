from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.schemas.dashboard import ProviderDashboardStats
from app.services.dashboard_service import DashboardService
from app.utils.dependencies import DbSession, ProviderUser

router = APIRouter(prefix="/provider/dashboard", tags=["Provider Dashboard"])


@router.get("/stats", response_model=ApiResponse[ProviderDashboardStats])
async def get_provider_dashboard_stats(
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[ProviderDashboardStats]:
    service = DashboardService(session)
    result = await service.get_provider_stats(current_user)
    return ApiResponse(data=result)
