"""API route handlers."""

from app.routers.admin_bookings import router as admin_bookings_router
from app.routers.admin_scheduling import router as admin_scheduling_router
from app.routers.admin_services import router as admin_services_router
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.health import router as health_router
from app.routers.provider_bookings import router as provider_bookings_router
from app.routers.provider_schedule import router as provider_schedule_router
from app.routers.provider_services import router as provider_services_router
from app.routers.scheduling import router as scheduling_router
from app.routers.services import router as services_router
from app.routers.users import router as users_router

__all__ = [
    "admin_bookings_router",
    "admin_scheduling_router",
    "admin_services_router",
    "auth_router",
    "bookings_router",
    "health_router",
    "provider_bookings_router",
    "provider_schedule_router",
    "provider_services_router",
    "scheduling_router",
    "services_router",
    "users_router",
]
