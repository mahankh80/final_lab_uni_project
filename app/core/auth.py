from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from jose import JWTError

from app.core.config import get_settings
from app.core.enums import UserRole
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import (
    create_access_token,
    create_refresh_token_jwt,
    decode_token,
    hash_token,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.token import Token, TokenPayload

settings = get_settings()


class AuthTokenManager:
    """Centralizes JWT and refresh-token lifecycle operations."""

    @staticmethod
    def build_token_payload(token: str) -> TokenPayload:
        try:
            payload = decode_token(token)
            return TokenPayload(**payload)
        except JWTError as exc:
            raise UnauthorizedException(
                details={"reason": "Invalid or expired token."},
            ) from exc

    @staticmethod
    def validate_access_token(token: str) -> TokenPayload:
        payload = AuthTokenManager.build_token_payload(token)
        if payload.sub is None:
            raise UnauthorizedException(details={"reason": "Invalid token subject."})
        if payload.type != "access":
            raise UnauthorizedException(details={"reason": "Invalid token type."})
        return payload

    @staticmethod
    def validate_refresh_token(token: str) -> TokenPayload:
        payload = AuthTokenManager.build_token_payload(token)
        if payload.sub is None:
            raise UnauthorizedException(details={"reason": "Invalid token subject."})
        if payload.type != "refresh":
            raise UnauthorizedException(details={"reason": "Invalid token type."})
        if payload.jti is None:
            raise UnauthorizedException(details={"reason": "Refresh token missing identifier."})
        return payload

    @staticmethod
    def create_token_pair(user: User) -> tuple[Token, RefreshToken]:
        roles = user.role_names
        refresh_record_id = uuid4()

        access = create_access_token(user.id, roles=roles)
        refresh_jwt = create_refresh_token_jwt(user.id, jti=refresh_record_id)

        refresh_record = RefreshToken(
            id=refresh_record_id,
            user_id=user.id,
            token_hash=hash_token(refresh_jwt),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
        )

        return Token(access_token=access, refresh_token=refresh_jwt), refresh_record

    @staticmethod
    def ensure_user_is_active(user: User) -> None:
        if user.is_deleted:
            raise UnauthorizedException(message="Account is no longer available.")
        if not user.is_active:
            raise ForbiddenException(message="Account is deactivated.")

    @staticmethod
    def ensure_user_has_role(user: User, *roles: UserRole) -> None:
        allowed = {role.value for role in roles}
        if not allowed.intersection(set(user.role_names)):
            raise ForbiddenException(
                details={
                    "required_roles": sorted(allowed),
                    "current_roles": user.role_names,
                }
            )

    @staticmethod
    def parse_user_id(payload: TokenPayload) -> UUID:
        try:
            return UUID(payload.sub)  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise UnauthorizedException(details={"reason": "Invalid user identifier."}) from exc
