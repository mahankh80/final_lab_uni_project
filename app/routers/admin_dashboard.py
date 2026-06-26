from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.schemas.dashboard import AdminDashboardStats
from app.services.dashboard_service import DashboardService
from app.utils.dependencies import AdminUser, DbSession

router = APIRouter(prefix="/admin/dashboard", tags=["Admin Dashboard"])


@router.get("/stats", response_model=ApiResponse[AdminDashboardStats])
async def get_admin_dashboard_stats(
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[AdminDashboardStats]:
    service = DashboardService(session)
    result = await service.get_admin_stats()
    return ApiResponse(data=result)
