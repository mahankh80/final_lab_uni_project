from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthTokenManager
from app.core.enums import RegisterableRole
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    UnauthorizedException,
)
from app.core.security import get_password_hash, hash_token, verify_password
from app.models.customer_profile import CustomerProfile
from app.models.provider_profile import ProviderProfile
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from app.schemas.token import Token


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.role_repo = RoleRepository(session)
        self.refresh_token_repo = RefreshTokenRepository(session)

    async def register(self, data: RegisterRequest) -> Token:
        if await self.user_repo.email_exists(data.email):
            raise ConflictException(
                message="A user with this email already exists.",
                details={"field": "email"},
            )

        role = await self.role_repo.get_by_name(data.role)
        if role is None:
            raise BadRequestException(message="Selected role is not available.")

        user = User(
            email=data.email.lower(),
            full_name=data.display_name,
            password_hash=get_password_hash(data.password),
            phone=data.phone,
        )
        await self.user_repo.add(user)

        if data.role == RegisterableRole.PROVIDER:
            profile = ProviderProfile(
                user_id=user.id,
                display_name=data.display_name,
            )
            self.session.add(profile)
        else:
            profile = CustomerProfile(
                user_id=user.id,
                display_name=data.display_name,
            )
            self.session.add(profile)

        await self.user_repo.assign_role(user, role)
        await self.session.flush()

        user = await self.user_repo.get_by_id_with_profiles(user.id)
        if user is None:
            raise BadRequestException(message="Failed to create user account.")

        tokens, refresh_record = AuthTokenManager.create_token_pair(user)
        await self.refresh_token_repo.add(refresh_record)
        return tokens

    async def login(
        self,
        data: LoginRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> Token:
        user = await self.user_repo.get_by_email_with_profiles(data.email.lower())
        if user is None or not verify_password(data.password, user.password_hash):
            raise UnauthorizedException(message="Invalid email or password.")

        AuthTokenManager.ensure_user_is_active(user)

        user.last_login_at = datetime.now(UTC)
        await self.session.flush()

        tokens, refresh_record = AuthTokenManager.create_token_pair(user)
        refresh_record.user_agent = user_agent
        refresh_record.ip_address = ip_address
        await self.refresh_token_repo.add(refresh_record)
        return tokens

    async def refresh_tokens(self, data: RefreshTokenRequest) -> Token:
        payload = AuthTokenManager.validate_refresh_token(data.refresh_token)
        user_id = AuthTokenManager.parse_user_id(payload)

        token_record = await self.refresh_token_repo.get_active_by_id(UUID(payload.jti))  # type: ignore[arg-type]
        if token_record is None:
            raise UnauthorizedException(message="Refresh token is invalid or has been revoked.")

        if token_record.token_hash != hash_token(data.refresh_token):
            await self.refresh_token_repo.revoke(token_record)
            raise UnauthorizedException(message="Refresh token mismatch detected.")

        if token_record.is_expired:
            await self.refresh_token_repo.revoke(token_record)
            raise UnauthorizedException(message="Refresh token has expired.")

        if token_record.user_id != user_id:
            raise UnauthorizedException(message="Refresh token subject mismatch.")

        user = await self.user_repo.get_by_id_with_profiles(user_id)
        if user is None:
            raise UnauthorizedException(message="User account not found.")

        AuthTokenManager.ensure_user_is_active(user)

        await self.refresh_token_repo.revoke(token_record)

        tokens, new_refresh_record = AuthTokenManager.create_token_pair(user)
        await self.refresh_token_repo.add(new_refresh_record)
        return tokens

    async def logout(self, data: LogoutRequest) -> None:
        payload = AuthTokenManager.validate_refresh_token(data.refresh_token)
        token_record = await self.refresh_token_repo.get_active_by_id(UUID(payload.jti))  # type: ignore[arg-type]

        if token_record is None:
            return

        if token_record.token_hash != hash_token(data.refresh_token):
            raise UnauthorizedException(message="Refresh token is invalid.")

        await self.refresh_token_repo.revoke(token_record)
