from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthTokenManager
from app.core.enums import UserRole
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import ChangePasswordRequest
from app.schemas.user import UpdateProfileRequest, UserProfileResponse, UserResponse


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.refresh_token_repo = RefreshTokenRepository(session)

    async def get_user_by_id(self, user_id: UUID) -> User:
        user = await self.user_repo.get_by_id_with_profiles(user_id)
        if user is None:
            raise UnauthorizedException(message="User account not found.")
        AuthTokenManager.ensure_user_is_active(user)
        return user

    async def change_password(self, user: User, data: ChangePasswordRequest) -> None:
        if not verify_password(data.current_password, user.password_hash):
            raise UnauthorizedException(message="Current password is incorrect.")

        user.password_hash = get_password_hash(data.new_password)
        await self.refresh_token_repo.revoke_all_for_user(user.id)
        await self.session.flush()

    async def update_profile(self, user: User, data: UpdateProfileRequest) -> User:
        if data.bio is not None and UserRole.PROVIDER.value not in user.role_names:
            raise BadRequestException(message="Bio can only be updated by service providers.")

        if data.phone is not None:
            user.phone = data.phone
        if data.full_name is not None:
            user.full_name = data.full_name
        if data.avatar is not None:
            user.avatar = data.avatar

        profile = self._get_primary_profile(user)
        if data.display_name is not None:
            profile.display_name = data.display_name
            if data.full_name is None:
                user.full_name = data.display_name
        if data.profile_image_url is not None:
            profile.profile_image_url = data.profile_image_url
        if data.address is not None:
            profile.address = data.address
        if data.bio is not None and user.provider_profile is not None:
            user.provider_profile.bio = data.bio
        if data.preferred_timezone is not None and user.customer_profile is not None:
            user.customer_profile.preferred_timezone = data.preferred_timezone

        await self.session.flush()
        refreshed = await self.user_repo.get_by_id_with_profiles(user.id)
        if refreshed is None:
            raise UnauthorizedException(message="User account not found.")
        return refreshed

    @staticmethod
    def build_user_response(user: User) -> UserResponse:
        profile = UserService._get_primary_profile(user)
        bio = user.provider_profile.bio if user.provider_profile else None
        preferred_timezone = (
            user.customer_profile.preferred_timezone if user.customer_profile else None
        )

        return UserResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            avatar=user.avatar,
            roles=user.role_names,
            primary_role=user.primary_role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            profile=UserProfileResponse(
                display_name=profile.display_name,
                profile_image_url=profile.profile_image_url,
                address=profile.address,
                bio=bio,
                preferred_timezone=preferred_timezone,
            ),
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    def _get_primary_profile(user: User):
        if user.provider_profile is not None:
            return user.provider_profile
        if user.customer_profile is not None:
            return user.customer_profile
        raise BadRequestException(message="User profile is not configured.")
