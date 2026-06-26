from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import BaseSchema


class UserProfileResponse(BaseSchema):
    display_name: str
    profile_image_url: str | None = None
    address: str | None = None
    bio: str | None = None
    preferred_timezone: str | None = None


class UserResponse(BaseSchema):
    id: UUID
    full_name: str
    email: EmailStr
    phone: str | None = None
    avatar: str | None = None
    roles: list[str]
    primary_role: str | None = None
    is_active: bool
    is_verified: bool
    profile: UserProfileResponse
    created_at: datetime
    updated_at: datetime


class UpdateProfileRequest(BaseSchema):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    display_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    avatar: str | None = Field(default=None, max_length=500)
    profile_image_url: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, max_length=1000)
    bio: str | None = Field(default=None, max_length=2000)
    preferred_timezone: str | None = Field(default=None, max_length=50)
