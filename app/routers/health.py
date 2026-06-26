from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.common import HealthResponse

settings = get_settings()

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
