import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import BadRequestException

settings = get_settings()

CONTENT_TYPE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def validate_image_upload(file: UploadFile) -> None:
    if file.content_type not in settings.allowed_image_content_types:
        raise BadRequestException(
            message="Unsupported image type.",
            details={
                "allowed_types": settings.allowed_image_content_types,
                "received_type": file.content_type,
            },
        )


async def _save_image(file: UploadFile, upload_root: Path) -> str:
    validate_image_upload(file)

    content = await file.read()
    if not content:
        raise BadRequestException(message="Uploaded image file is empty.")

    if len(content) > settings.max_upload_size_bytes:
        raise BadRequestException(
            message="Image file exceeds maximum allowed size.",
            details={"max_bytes": settings.max_upload_size_bytes},
        )

    extension = CONTENT_TYPE_EXTENSIONS.get(file.content_type or "", ".bin")
    upload_root.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4()}{extension}"
    destination = upload_root / filename
    destination.write_bytes(content)

    return filename


async def save_service_image(
    file: UploadFile,
    *,
    service_id: uuid.UUID,
) -> str:
    upload_root = Path(settings.upload_dir) / "services" / str(service_id)
    filename = await _save_image(file, upload_root)
    return f"/uploads/services/{service_id}/{filename}"


async def save_user_avatar(
    file: UploadFile,
    *,
    user_id: uuid.UUID,
) -> str:
    upload_root = Path(settings.upload_dir) / "avatars" / str(user_id)
    filename = await _save_image(file, upload_root)
    return f"/uploads/avatars/{user_id}/{filename}"


def delete_upload_file(image_url: str | None) -> None:
    if not image_url or not image_url.startswith("/uploads/"):
        return

    relative_path = image_url.removeprefix("/uploads/")
    file_path = Path(settings.upload_dir) / relative_path
    if file_path.is_file():
        file_path.unlink()


def delete_service_image_file(image_url: str | None) -> None:
    delete_upload_file(image_url)
