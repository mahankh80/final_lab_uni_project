from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import NotificationType
from app.core.exceptions import NotFoundException
from app.models.notification import Notification
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.schemas.common import PaginatedResponse
from app.schemas.notification import NotificationListQuery, NotificationResponse


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.notification_repo = NotificationRepository(session)

    async def notify_user(
        self,
        *,
        user_id: UUID,
        title: str,
        message: str,
        notification_type: NotificationType,
        payload: dict | None = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type.value,
            payload=payload,
        )
        return await self.notification_repo.add(notification)

    async def list_my_notifications(
        self,
        user: User,
        query: NotificationListQuery,
    ) -> PaginatedResponse[NotificationResponse]:
        offset = (query.page - 1) * query.size
        notifications, total = await self.notification_repo.list_by_user(
            user.id,
            unread_only=query.unread_only,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(item) for item in notifications],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def mark_as_read(self, user: User, notification_id: UUID) -> NotificationResponse:
        notification = await self.notification_repo.get_by_id(notification_id)
        if notification is None or notification.user_id != user.id:
            raise NotFoundException(message="Notification not found.")

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = datetime.now(UTC)
            await self.session.flush()

        return self.build_response(notification)

    async def mark_all_as_read(self, user: User) -> int:
        return await self.notification_repo.mark_all_read(user.id)

    async def unread_count(self, user: User) -> int:
        return await self.notification_repo.count_unread(user.id)

    @staticmethod
    def build_response(notification: Notification) -> NotificationResponse:
        return NotificationResponse(
            id=notification.id,
            title=notification.title,
            message=notification.message,
            notification_type=NotificationType(notification.notification_type),
            is_read=notification.is_read,
            read_at=notification.read_at,
            payload=notification.payload,
            created_at=notification.created_at,
        )
