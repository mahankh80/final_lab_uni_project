from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthTokenManager
from app.core.database import get_db
from app.core.enums import UserRole
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.models.user import User
from app.services.user_service import UserService

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    auto_error=False,
)

DbSession = Annotated[AsyncSession, Depends(get_db)]
TokenDep = Annotated[str | None, Depends(oauth2_scheme)]


async def get_current_user(
    token: TokenDep,
    session: DbSession,
) -> User:
    if token is None:
        raise UnauthorizedException()

    payload = AuthTokenManager.validate_access_token(token)
    user_id = AuthTokenManager.parse_user_id(payload)

    user_service = UserService(session)
    user = await user_service.get_user_by_id(user_id)
    return user


async def get_current_user_optional(
    token: TokenDep,
    session: DbSession,
) -> User | None:
    if token is None:
        return None

    try:
        return await get_current_user(token, session)
    except UnauthorizedException:
        return None


def require_roles(*allowed_roles: UserRole) -> Callable:
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        allowed = {role.value for role in allowed_roles}
        if not allowed.intersection(set(current_user.role_names)):
            raise ForbiddenException(
                details={
                    "required_roles": sorted(allowed),
                    "current_roles": current_user.role_names,
                }
            )
        return current_user

    return role_checker


async def require_authenticated(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


RequireAuthenticated = Depends(require_authenticated)
RequireAdmin = Depends(require_roles(UserRole.ADMIN))
RequireProvider = Depends(require_roles(UserRole.PROVIDER))
RequireCustomer = Depends(require_roles(UserRole.CUSTOMER))
RequireAdminOrProvider = Depends(require_roles(UserRole.ADMIN, UserRole.PROVIDER))

CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, RequireAdmin]
ProviderUser = Annotated[User, RequireProvider]
CustomerUser = Annotated[User, RequireCustomer]
OptionalUser = Annotated[User | None, Depends(get_current_user_optional)]


def get_client_meta(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    forwarded_for = request.headers.get("x-forwarded-for")
    ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else request.client.host if request.client else None
    return user_agent, ip_address
