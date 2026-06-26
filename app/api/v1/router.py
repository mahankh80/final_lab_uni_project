from fastapi import APIRouter

from app.routers.admin_bookings import router as admin_bookings_router
from app.routers.admin_categories import router as admin_categories_router
from app.routers.admin_dashboard import router as admin_dashboard_router
from app.routers.admin_reviews import router as admin_reviews_router
from app.routers.admin_scheduling import router as admin_scheduling_router
from app.routers.admin_services import router as admin_services_router
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.categories import router as categories_router
from app.routers.health import router as health_router
from app.routers.notifications import router as notifications_router
from app.routers.payments import router as payments_router
from app.routers.provider_bookings import router as provider_bookings_router
from app.routers.provider_dashboard import router as provider_dashboard_router
from app.routers.provider_schedule import router as provider_schedule_router
from app.routers.provider_services import router as provider_services_router
from app.routers.providers import router as providers_router
from app.routers.reports import router as reports_router
from app.routers.reviews import router as reviews_router
from app.routers.scheduling import router as scheduling_router
from app.routers.services import router as services_router
from app.routers.users import router as users_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(providers_router)
api_v1_router.include_router(categories_router)
api_v1_router.include_router(services_router)
api_v1_router.include_router(bookings_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(reviews_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(provider_services_router)
api_v1_router.include_router(provider_bookings_router)
api_v1_router.include_router(provider_dashboard_router)
api_v1_router.include_router(admin_services_router)
api_v1_router.include_router(admin_categories_router)
api_v1_router.include_router(admin_bookings_router)
api_v1_router.include_router(admin_dashboard_router)
api_v1_router.include_router(admin_reviews_router)
api_v1_router.include_router(provider_schedule_router)
api_v1_router.include_router(scheduling_router)
api_v1_router.include_router(admin_scheduling_router)
