from fastapi import APIRouter, Request, status

from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from app.schemas.common import ApiResponse, MessageResponse
from app.schemas.token import Token
from app.services.auth_service import AuthService
from app.utils.dependencies import DbSession, get_client_meta

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[Token],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer or provider account",
)
async def register(data: RegisterRequest, session: DbSession) -> ApiResponse[Token]:
    auth_service = AuthService(session)
    tokens = await auth_service.register(data)
    return ApiResponse(message="Registration successful.", data=tokens)


@router.post(
    "/login",
    response_model=ApiResponse[Token],
    summary="Authenticate with email and password",
)
async def login(data: LoginRequest, request: Request, session: DbSession) -> ApiResponse[Token]:
    user_agent, ip_address = get_client_meta(request)
    auth_service = AuthService(session)
    tokens = await auth_service.login(
        data,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return ApiResponse(message="Login successful.", data=tokens)


@router.post(
    "/refresh",
    response_model=ApiResponse[Token],
    summary="Refresh access token using a valid refresh token",
)
async def refresh_tokens(data: RefreshTokenRequest, session: DbSession) -> ApiResponse[Token]:
    auth_service = AuthService(session)
    tokens = await auth_service.refresh_tokens(data)
    return ApiResponse(message="Token refreshed successfully.", data=tokens)


@router.post(
    "/logout",
    response_model=ApiResponse[MessageResponse],
    summary="Invalidate a refresh token",
)
async def logout(data: LogoutRequest, session: DbSession) -> ApiResponse[MessageResponse]:
    auth_service = AuthService(session)
    await auth_service.logout(data)
    return ApiResponse(
        message="Logout successful.",
        data=MessageResponse(message="Refresh token revoked."),
    )
