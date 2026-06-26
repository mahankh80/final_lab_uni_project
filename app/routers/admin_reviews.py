from uuid import UUID

from fastapi import APIRouter, Query

from app.schemas.common import ApiResponse, MessageResponse, PaginatedResponse
from app.schemas.review import ReviewListQuery, ReviewResponse
from app.services.review_service import ReviewService
from app.utils.dependencies import AdminUser, DbSession, ProviderUser

router = APIRouter(prefix="/admin/reviews", tags=["Admin Reviews"])


@router.delete("/{review_id}", response_model=ApiResponse[MessageResponse])
async def delete_review(
    review_id: UUID,
    session: DbSession,
    _: AdminUser,
) -> ApiResponse[MessageResponse]:
    service = ReviewService(session)
    await service.delete_review_admin(review_id)
    return ApiResponse(
        message="Review deleted successfully.",
        data=MessageResponse(message="Review has been removed."),
    )
