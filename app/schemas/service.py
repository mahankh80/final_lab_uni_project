from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field, field_validator

from app.core.enums import ServiceSortOption
from app.schemas.common import BaseSchema


class CategorySummary(BaseSchema):
    id: UUID
    title: str
    slug: str
    icon: str | None = None
    color: str | None = None


class ProviderSummary(BaseSchema):
    id: UUID
    display_name: str


class ServiceBaseResponse(BaseSchema):
    id: UUID
    provider_id: UUID
    category_id: UUID
    title: str
    slug: str
    short_description: str | None = None
    price: Decimal
    duration_minutes: int
    currency: str
    image_url: str
    is_active: bool
    average_rating: Decimal
    total_reviews: int
    total_bookings: int
    is_bookable: bool
    category: CategorySummary
    provider: ProviderSummary
    created_at: datetime
    updated_at: datetime


class ServiceDetailResponse(ServiceBaseResponse):
    full_description: str | None = None


class ServiceCreateRequest(BaseSchema):
    category_id: UUID
    title: str = Field(min_length=3, max_length=200)
    slug: str | None = Field(default=None, min_length=3, max_length=220)
    short_description: str | None = Field(default=None, max_length=500)
    full_description: str | None = Field(default=None, max_length=10000)
    price: Decimal = Field(ge=0, decimal_places=2)
    duration_minutes: int = Field(gt=0, le=24 * 60)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    is_active: bool = True

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class ServiceUpdateRequest(BaseSchema):
    category_id: UUID | None = None
    title: str | None = Field(default=None, min_length=3, max_length=200)
    slug: str | None = Field(default=None, min_length=3, max_length=220)
    short_description: str | None = Field(default=None, max_length=500)
    full_description: str | None = Field(default=None, max_length=10000)
    price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    duration_minutes: int | None = Field(default=None, gt=0, le=24 * 60)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    is_active: bool | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None


class ServiceListQuery(BaseSchema):
    title: str | None = None
    category_id: UUID | None = None
    provider_id: UUID | None = None
    provider_name: str | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    min_rating: Decimal | None = Field(default=None, ge=0, le=5)
    max_duration: int | None = Field(default=None, gt=0)
    only_active: bool = True
    include_inactive: bool = False
    sort_by: ServiceSortOption = ServiceSortOption.NEWEST
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
