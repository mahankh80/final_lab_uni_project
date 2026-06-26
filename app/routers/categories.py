from uuid import UUID

from fastapi import APIRouter

from app.schemas.category import CategoryResponse
from app.schemas.common import ApiResponse
from app.services.category_service import CategoryService
from app.utils.dependencies import DbSession

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=ApiResponse[list[CategoryResponse]])
async def list_categories(session: DbSession) -> ApiResponse[list[CategoryResponse]]:
    service = CategoryService(session)
    result = await service.list_active_categories()
    return ApiResponse(data=result)


@router.get("/{category_id}", response_model=ApiResponse[CategoryResponse])
async def get_category(category_id: UUID, session: DbSession) -> ApiResponse[CategoryResponse]:
    service = CategoryService(session)
    result = await service.get_public_category(category_id)
    return ApiResponse(data=result)
