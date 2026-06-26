from uuid import UUID

from fastapi import APIRouter, Query

from app.schemas.category import CategoryCreateRequest, CategoryResponse, CategoryUpdateRequest
from app.schemas.common import ApiResponse, MessageResponse
from app.services.category_service import CategoryService
from app.utils.dependencies import AdminUser, DbSession

router = APIRouter(prefix="/admin/categories", tags=["Admin Categories"])


@router.get("", response_model=ApiResponse[list[CategoryResponse]])
async def list_categories_admin(
    session: DbSession,
    _: AdminUser,
    include_inactive: bool = Query(default=True),
) -> ApiResponse[list[CategoryResponse]]:
    service = CategoryService(session)
    result = await service.list_all_categories(include_inactive=include_inactive)
    return ApiResponse(data=result)


@router.post("", response_model=ApiResponse[CategoryResponse])
async def create_category(
    data: CategoryCreateRequest,
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[CategoryResponse]:
    service = CategoryService(session)
    result = await service.create_category(data)
    return ApiResponse(message="Category created successfully.", data=result)


@router.get("/{category_id}", response_model=ApiResponse[CategoryResponse])
async def get_category_admin(
    category_id: UUID,
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[CategoryResponse]:
    service = CategoryService(session)
    result = await service.get_category(category_id)
    return ApiResponse(data=result)


@router.put("/{category_id}", response_model=ApiResponse[CategoryResponse])
async def update_category(
    category_id: UUID,
    data: CategoryUpdateRequest,
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[CategoryResponse]:
    service = CategoryService(session)
    result = await service.update_category(category_id, data)
    return ApiResponse(message="Category updated successfully.", data=result)


@router.delete("/{category_id}", response_model=ApiResponse[MessageResponse])
async def delete_category(
    category_id: UUID,
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[MessageResponse]:
    service = CategoryService(session)
    await service.delete_category(category_id)
    return ApiResponse(
        message="Category deleted successfully.",
        data=MessageResponse(message="Category has been soft-deleted."),
    )
