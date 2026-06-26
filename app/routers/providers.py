from uuid import UUID

from fastapi import APIRouter, File, UploadFile

from app.schemas.common import ApiResponse
from app.schemas.profile import (
    ProviderProfileResponse,
    ProviderProfileUpdateRequest,
    PublicProviderProfileResponse,
)
from app.schemas.user import UserResponse
from app.services.profile_service import ProfileService
from app.services.user_service import UserService
from app.utils.dependencies import DbSession, ProviderUser

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get(
    "/me/profile",
    response_model=ApiResponse[ProviderProfileResponse],
    summary="Get authenticated provider profile",
)
async def get_my_provider_profile(
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[ProviderProfileResponse]:
    service = ProfileService(session)
    result = await service.get_my_provider_profile(current_user)
    return ApiResponse(data=result)


@router.put(
    "/me/profile",
    response_model=ApiResponse[ProviderProfileResponse],
    summary="Update authenticated provider profile",
)
async def update_my_provider_profile(
    data: ProviderProfileUpdateRequest,
    session: DbSession,
    current_user: ProviderUser,
) -> ApiResponse[ProviderProfileResponse]:
    service = ProfileService(session)
    result = await service.update_provider_profile(current_user, data)
    return ApiResponse(message="Provider profile updated successfully.", data=result)


@router.put(
    "/me/avatar",
    response_model=ApiResponse[UserResponse],
    summary="Upload provider avatar image",
)
async def upload_provider_avatar(
    session: DbSession,
    current_user: ProviderUser,
    file: UploadFile = File(...),
) -> ApiResponse[UserResponse]:
    service = ProfileService(session)
    updated = await service.upload_avatar(current_user, file)
    user_service = UserService(session)
    refreshed = await user_service.get_user_by_id(updated.id)
    return ApiResponse(
        message="Avatar uploaded successfully.",
        data=UserService.build_user_response(refreshed),
    )


@router.get(
    "/{provider_id}",
    response_model=ApiResponse[PublicProviderProfileResponse],
    summary="View a provider's public profile",
)
async def get_provider_profile(
    provider_id: UUID,
    session: DbSession,
) -> ApiResponse[PublicProviderProfileResponse]:
    service = ProfileService(session)
    result = await service.get_public_provider_profile(provider_id)
    return ApiResponse(data=result)
