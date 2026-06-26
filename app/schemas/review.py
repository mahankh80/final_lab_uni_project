from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.common import BaseSchema


class CreateReviewRequest(BaseSchema):
    booking_id: UUID
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("comment")
    @classmethod
    def strip_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class ReviewResponse(BaseSchema):
    id: UUID
    booking_id: UUID
    customer_id: UUID
    customer_name: str
    service_id: UUID
    service_title: str
    provider_id: UUID
    rating: int
    comment: str | None
    is_visible: bool
    created_at: datetime
    updated_at: datetime


class ReviewListQuery(BaseSchema):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
