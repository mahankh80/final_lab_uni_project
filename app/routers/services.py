from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile, status

from app.schemas.common import ApiResponse, MessageResponse, PaginatedResponse
from app.schemas.review import ReviewListQuery, ReviewResponse
from app.schemas.service import (
    ServiceCreateRequest,
    ServiceDetailResponse,
    ServiceListQuery,
    ServiceUpdateRequest,
)
from app.services.review_service import ReviewService
from app.services.service_management_service import ServiceManagementService
from app.utils.dependencies import (
    CurrentUser,
    DbSession,
    OptionalUser,
    ProviderUser,
)

router = APIRouter(prefix="/services", tags=["Services"])


@router.post(
    "",
    response_model=ApiResponse[ServiceDetailResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new service (Provider only)",
)
async def create_service(
    data: ServiceCreateRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.create_service(current_user, data)
    return ApiResponse(message="Service created successfully.", data=result)


@router.get(
    "",
    response_model=ApiResponse[PaginatedResponse[ServiceDetailResponse]],
    summary="Browse and search services",
)
async def list_services(
    session: DbSession,
    current_user: OptionalUser,
    query: ServiceListQuery = Depends(),
) -> ApiResponse[PaginatedResponse[ServiceDetailResponse]]:
    service = ServiceManagementService(session)
    result = await service.list_services(current_user, query)
    return ApiResponse(data=result)


@router.get(
    "/{service_id}",
    response_model=ApiResponse[ServiceDetailResponse],
    summary="Get service details",
)
async def get_service(
    service_id: UUID,
    session: DbSession,
    current_user: OptionalUser,
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.get_service(current_user, service_id)
    return ApiResponse(data=result)


@router.get(
    "/{service_id}/reviews",
    response_model=ApiResponse[PaginatedResponse[ReviewResponse]],
    summary="List reviews for a service",
)
async def list_service_reviews(
    service_id: UUID,
    session: DbSession,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PaginatedResponse[ReviewResponse]]:
    query = ReviewListQuery(page=page, size=size)
    review_service = ReviewService(session)
    result = await review_service.list_service_reviews(service_id, query)
    return ApiResponse(data=result)


@router.put(
    "/{service_id}",
    response_model=ApiResponse[ServiceDetailResponse],
    summary="Update a service (Owner Provider or Admin)",
)
async def update_service(
    service_id: UUID,
    data: ServiceUpdateRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.update_service(current_user, service_id, data)
    return ApiResponse(message="Service updated successfully.", data=result)


@router.put(
    "/{service_id}/image",
    response_model=ApiResponse[ServiceDetailResponse],
    summary="Upload or replace service image (Owner Provider or Admin)",
)
async def upload_service_image(
    service_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> ApiResponse[ServiceDetailResponse]:
    service = ServiceManagementService(session)
    result = await service.upload_service_image(current_user, service_id, file)
    return ApiResponse(message="Service image updated successfully.", data=result)


@router.delete(
    "/{service_id}",
    response_model=ApiResponse[MessageResponse],
    summary="Soft-delete a service (Owner Provider or Admin)",
)
async def delete_service(
    service_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[MessageResponse]:
    service = ServiceManagementService(session)
    await service.delete_service(current_user, service_id)
    return ApiResponse(
        message="Service deleted successfully.",
        data=MessageResponse(message="The service has been soft-deleted."),
    )
