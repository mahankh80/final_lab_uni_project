from fastapi import APIRouter, File, UploadFile, status

from app.schemas.auth import ChangePasswordRequest
from app.schemas.common import ApiResponse, MessageResponse
from app.schemas.user import UpdateProfileRequest, UserResponse
from app.services.profile_service import ProfileService
from app.services.user_service import UserService
from app.utils.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=ApiResponse[UserResponse],
    summary="Get the authenticated user's profile",
)
async def get_current_user_profile(current_user: CurrentUser) -> ApiResponse[UserResponse]:
    return ApiResponse(
        data=UserService.build_user_response(current_user),
    )


@router.put(
    "/me",
    response_model=ApiResponse[UserResponse],
    summary="Update the authenticated user's profile",
)
async def update_current_user_profile(
    data: UpdateProfileRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ApiResponse[UserResponse]:
    user_service = UserService(session)
    updated_user = await user_service.update_profile(current_user, data)
    return ApiResponse(
        message="Profile updated successfully.",
        data=UserService.build_user_response(updated_user),
    )


@router.put(
    "/change-password",
    response_model=ApiResponse[MessageResponse],
    summary="Change the authenticated user's password",
)
async def change_password(
    data: ChangePasswordRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ApiResponse[MessageResponse]:
    user_service = UserService(session)
    await user_service.change_password(current_user, data)
    return ApiResponse(
        message="Password changed successfully.",
        data=MessageResponse(message="Your password has been updated."),
    )


@router.put(
    "/me/avatar",
    response_model=ApiResponse[UserResponse],
    summary="Upload user avatar image",
)
async def upload_avatar(
    current_user: CurrentUser,
    session: DbSession,
    file: UploadFile = File(...),
) -> ApiResponse[UserResponse]:
    profile_service = ProfileService(session)
    updated = await profile_service.upload_avatar(current_user, file)
    user_service = UserService(session)
    refreshed = await user_service.get_user_by_id(updated.id)
    return ApiResponse(
        message="Avatar uploaded successfully.",
        data=UserService.build_user_response(refreshed),
    )
