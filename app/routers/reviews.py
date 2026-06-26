from uuid import UUID

from fastapi import APIRouter, Query

from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.review import CreateReviewRequest, ReviewListQuery, ReviewResponse
from app.services.review_service import ReviewService
from app.utils.dependencies import CustomerUser, DbSession, ProviderUser

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ApiResponse[ReviewResponse])
async def create_review(
    data: CreateReviewRequest,
    session: DbSession,
    current_user: CustomerUser,
) -> ApiResponse[ReviewResponse]:
    service = ReviewService(session)
    result = await service.create_review(current_user, data)
    return ApiResponse(message="Review submitted successfully.", data=result)


@router.get("/me", response_model=ApiResponse[PaginatedResponse[ReviewResponse]])
async def list_my_reviews(
    session: DbSession,
    current_user: CustomerUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PaginatedResponse[ReviewResponse]]:
    query = ReviewListQuery(page=page, size=size)
    service = ReviewService(session)
    result = await service.list_my_reviews(current_user, query)
    return ApiResponse(data=result)


@router.get("/provider/me", response_model=ApiResponse[PaginatedResponse[ReviewResponse]])
async def list_provider_reviews(
    session: DbSession,
    current_user: ProviderUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PaginatedResponse[ReviewResponse]]:
    query = ReviewListQuery(page=page, size=size)
    service = ReviewService(session)
    result = await service.list_provider_reviews(current_user, query)
    return ApiResponse(data=result)
