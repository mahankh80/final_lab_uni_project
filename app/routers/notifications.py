from uuid import UUID

from fastapi import APIRouter, Query

from app.schemas.common import ApiResponse, MessageResponse, PaginatedResponse
from app.schemas.notification import NotificationListQuery, NotificationResponse
from app.services.notification_service import NotificationService
from app.utils.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/me", response_model=ApiResponse[PaginatedResponse[NotificationResponse]])
async def list_my_notifications(
    session: DbSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = Query(default=False),
) -> ApiResponse[PaginatedResponse[NotificationResponse]]:
    query = NotificationListQuery(page=page, size=size, unread_only=unread_only)
    service = NotificationService(session)
    result = await service.list_my_notifications(current_user, query)
    return ApiResponse(data=result)


@router.get("/unread-count", response_model=ApiResponse[dict])
async def get_unread_count(
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[dict]:
    service = NotificationService(session)
    count = await service.unread_count(current_user)
    return ApiResponse(data={"unread_count": count})


@router.patch("/{notification_id}/read", response_model=ApiResponse[NotificationResponse])
async def mark_notification_read(
    notification_id: UUID,
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[NotificationResponse]:
    service = NotificationService(session)
    result = await service.mark_as_read(current_user, notification_id)
    return ApiResponse(message="Notification marked as read.", data=result)


@router.patch("/read-all", response_model=ApiResponse[MessageResponse])
async def mark_all_notifications_read(
    session: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[MessageResponse]:
    service = NotificationService(session)
    count = await service.mark_all_as_read(current_user)
    return ApiResponse(
        message=f"{count} notification(s) marked as read.",
        data=MessageResponse(message=f"{count} notification(s) marked as read."),
    )
