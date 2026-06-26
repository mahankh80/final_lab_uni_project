from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRole
from app.core.exceptions import BadRequestException, ForbiddenException
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.provider_profile_repository import ProviderProfileRepository
from app.schemas.dashboard import AdminDashboardStats, ProviderDashboardStats


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.dashboard_repo = DashboardRepository(session)
        self.provider_repo = ProviderProfileRepository(session)

    async def get_admin_stats(self) -> AdminDashboardStats:
        return AdminDashboardStats(
            total_users=await self.dashboard_repo.count_users(),
            users_by_role=await self.dashboard_repo.count_users_by_role(),
            total_services=await self.dashboard_repo.count_services(),
            active_services=await self.dashboard_repo.count_services(only_active=True),
            inactive_services=await self.dashboard_repo.count_services(only_active=False),
            total_bookings=await self.dashboard_repo.count_bookings(),
            bookings_by_status=await self.dashboard_repo.count_bookings_by_status(),
            total_revenue=await self.dashboard_repo.total_revenue(),
            total_payments=await self.dashboard_repo.count_payments(),
            top_providers=await self.dashboard_repo.top_providers(),
            top_services=await self.dashboard_repo.top_services(),
        )

    async def get_provider_stats(self, user: User) -> ProviderDashboardStats:
        provider = self._require_provider(user)
        counts = await self.dashboard_repo.provider_booking_counts(provider.id)
        avg_rating, total_reviews = await self.dashboard_repo.provider_average_rating(provider.id)

        return ProviderDashboardStats(
            total_services=await self._count_all_services(provider.id),
            active_services=await self.provider_repo.count_active_services(provider.id),
            total_bookings=sum(counts.values()),
            pending_bookings=counts.get("pending", 0),
            confirmed_bookings=counts.get("confirmed", 0),
            completed_bookings=counts.get("completed", 0),
            total_revenue=await self.dashboard_repo.total_revenue(provider_id=provider.id),
            upcoming_reservations=await self.dashboard_repo.provider_upcoming_reservations(provider.id),
            average_rating=avg_rating,
            total_reviews=total_reviews,
        )

    async def _count_all_services(self, provider_id: UUID) -> int:
        from sqlalchemy import func, select

        from app.models.service import Service

        stmt = (
            select(func.count())
            .select_from(Service)
            .where(Service.provider_id == provider_id)
            .where(Service.deleted_at.is_(None))
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def _count_inactive_services(self, provider_id: UUID) -> int:
        from sqlalchemy import func, select

        from app.models.service import Service

        stmt = (
            select(func.count())
            .select_from(Service)
            .where(Service.provider_id == provider_id)
            .where(Service.is_active.is_(False))
            .where(Service.deleted_at.is_(None))
        )
        return int((await self.session.execute(stmt)).scalar_one())

    @staticmethod
    def _require_provider(user: User):
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Provider access is required.")
        if user.provider_profile is None:
            raise BadRequestException(message="Provider profile is not configured.")
        return user.provider_profile
