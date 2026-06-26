from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRole
from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.models.user import User
from app.repositories.provider_profile_repository import ProviderProfileRepository
from app.schemas.profile import (
    ProviderProfileResponse,
    ProviderProfileUpdateRequest,
    PublicProviderProfileResponse,
    SocialLinks,
)
from app.utils.files import delete_upload_file, save_user_avatar


class ProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.provider_repo = ProviderProfileRepository(session)

    async def get_public_provider_profile(self, provider_id: UUID) -> PublicProviderProfileResponse:
        provider = await self.provider_repo.get_by_id_public(provider_id)
        if provider is None:
            raise NotFoundException(message="Provider not found.")
        return await self._build_public_response(provider)

    async def get_my_provider_profile(self, user: User) -> ProviderProfileResponse:
        provider = self._require_provider_profile(user)
        return await self._build_provider_response(provider)

    async def update_provider_profile(
        self,
        user: User,
        data: ProviderProfileUpdateRequest,
    ) -> ProviderProfileResponse:
        provider = self._require_provider_profile(user)

        if data.display_name is not None:
            provider.display_name = data.display_name
            user.full_name = data.display_name
        if data.bio is not None:
            provider.bio = data.bio
        if data.address is not None:
            provider.address = data.address
        if data.phone is not None:
            user.phone = data.phone
        if data.timezone is not None:
            provider.timezone = data.timezone
        if data.social_links is not None:
            provider.social_links = data.social_links.model_dump(exclude_none=True)

        await self.session.flush()
        refreshed = await self.provider_repo.get_by_user_id(user.id)
        if refreshed is None:
            raise BadRequestException(message="Failed to update provider profile.")
        return await self._build_provider_response(refreshed)

    async def upload_avatar(self, user: User, file: UploadFile) -> User:
        old_avatar = user.avatar
        avatar_url = await save_user_avatar(file, user_id=user.id)
        user.avatar = avatar_url

        if user.provider_profile is not None:
            user.provider_profile.profile_image_url = avatar_url
        if user.customer_profile is not None:
            user.customer_profile.profile_image_url = avatar_url

        await self.session.flush()
        delete_upload_file(old_avatar)
        return user

    async def _build_public_response(self, provider) -> PublicProviderProfileResponse:
        avg_rating, total_reviews = await self.provider_repo.average_rating(provider.id)
        active_services = await self.provider_repo.count_active_services(provider.id)
        user = provider.user
        avatar = user.avatar or provider.profile_image_url

        return PublicProviderProfileResponse(
            id=provider.id,
            display_name=provider.display_name,
            bio=provider.bio,
            address=provider.address,
            avatar=avatar,
            profile_image_url=provider.profile_image_url,
            timezone=provider.timezone,
            social_links=self._parse_social_links(provider.social_links),
            average_rating=round(avg_rating, 2),
            total_reviews=total_reviews,
            active_services_count=active_services,
        )

    async def _build_provider_response(self, provider) -> ProviderProfileResponse:
        public = await self._build_public_response(provider)
        return ProviderProfileResponse(
            **public.model_dump(),
            phone=provider.user.phone,
        )

    @staticmethod
    def _parse_social_links(raw: dict | None) -> SocialLinks | None:
        if not raw:
            return None
        return SocialLinks.model_validate(raw)

    @staticmethod
    def _require_provider_profile(user: User):
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Provider access is required.")
        if user.provider_profile is None:
            raise BadRequestException(message="Provider profile is not configured.")
        return user.provider_profile
