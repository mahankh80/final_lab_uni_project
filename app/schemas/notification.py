from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.core.enums import NotificationType
from app.schemas.common import BaseSchema


class NotificationResponse(BaseSchema):
    id: UUID
    title: str
    message: str
    notification_type: NotificationType
    is_read: bool
    read_at: datetime | None
    payload: dict | None
    created_at: datetime


class NotificationListQuery(BaseSchema):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
    unread_only: bool = False
