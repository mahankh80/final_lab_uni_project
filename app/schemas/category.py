from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class CategoryResponse(BaseSchema):
    id: UUID
    title: str
    slug: str
    icon: str | None
    color: str | None
    description: str | None
    is_active: bool
    created_at: datetime


class CategoryCreateRequest(BaseSchema):
    title: str = Field(min_length=2, max_length=100)
    slug: str | None = Field(default=None, min_length=2, max_length=120)
    icon: str | None = Field(default=None, max_length=50)
    color: str | None = Field(default=None, max_length=20)
    description: str | None = Field(default=None, max_length=500)
    is_active: bool = True


class CategoryUpdateRequest(BaseSchema):
    title: str | None = Field(default=None, min_length=2, max_length=100)
    slug: str | None = Field(default=None, min_length=2, max_length=120)
    icon: str | None = Field(default=None, max_length=50)
    color: str | None = Field(default=None, max_length=20)
    description: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None
