from uuid import UUID

from pydantic import Field, HttpUrl

from app.schemas.common import BaseSchema


class SocialLinks(BaseSchema):
    website: HttpUrl | None = None
    instagram: str | None = Field(default=None, max_length=100)
    telegram: str | None = Field(default=None, max_length=100)
    whatsapp: str | None = Field(default=None, max_length=20)


class ProviderProfileUpdateRequest(BaseSchema):
    display_name: str | None = Field(default=None, min_length=2, max_length=150)
    bio: str | None = Field(default=None, max_length=2000)
    address: str | None = Field(default=None, max_length=1000)
    phone: str | None = Field(default=None, max_length=20)
    timezone: str | None = Field(default=None, max_length=50)
    social_links: SocialLinks | None = None


class ProviderProfileResponse(BaseSchema):
    id: UUID
    display_name: str
    bio: str | None
    address: str | None
    phone: str | None
    avatar: str | None
    profile_image_url: str | None
    timezone: str
    social_links: SocialLinks | None
    average_rating: float
    total_reviews: int
    active_services_count: int


class PublicProviderProfileResponse(BaseSchema):
    id: UUID
    display_name: str
    bio: str | None
    address: str | None
    avatar: str | None
    profile_image_url: str | None
    timezone: str
    social_links: SocialLinks | None
    average_rating: float
    total_reviews: int
    active_services_count: int
