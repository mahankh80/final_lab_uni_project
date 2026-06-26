import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import ConflictException, UnauthorizedException
from app.services.auth_service import AuthService
from app.schemas.auth import LoginRequest, RegisterRequest
from app.core.enums import RegisterableRole


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email():
    session = AsyncMock()
    service = AuthService(session)
    service.user_repo = AsyncMock()
    service.user_repo.email_exists = AsyncMock(return_value=True)

    data = RegisterRequest(
        email="test@example.com",
        password="Password123!",
        password_confirmation="Password123!",
        role=RegisterableRole.CUSTOMER,
        display_name="Test User",
    )

    with pytest.raises(ConflictException):
        await service.register(data)


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials():
    session = AsyncMock()
    service = AuthService(session)
    service.user_repo = AsyncMock()
    service.user_repo.get_by_email_with_profiles = AsyncMock(return_value=None)

    with pytest.raises(UnauthorizedException):
        await service.login(LoginRequest(email="missing@example.com", password="wrong"))
