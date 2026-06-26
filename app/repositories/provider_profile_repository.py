from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.repositories.base import BaseRepository


class ProviderProfileRepository(BaseRepository[ProviderProfile]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ProviderProfile)

    async def get_by_id_public(self, provider_id: UUID) -> ProviderProfile | None:
        stmt = (
            select(ProviderProfile)
            .options(selectinload(ProviderProfile.user))
            .where(ProviderProfile.id == provider_id)
            .where(ProviderProfile.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: UUID) -> ProviderProfile | None:
        stmt = (
            select(ProviderProfile)
            .options(selectinload(ProviderProfile.user))
            .where(ProviderProfile.user_id == user_id)
            .where(ProviderProfile.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def count_active_services(self, provider_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Service)
            .where(Service.provider_id == provider_id)
            .where(Service.is_active.is_(True))
            .where(Service.deleted_at.is_(None))
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def average_rating(self, provider_id: UUID) -> tuple[float, int]:
        from app.models.review import Review

        stmt = (
            select(func.avg(Review.rating), func.count())
            .where(Review.provider_id == provider_id)
            .where(Review.is_visible.is_(True))
            .where(Review.deleted_at.is_(None))
        )
        avg_rating, total = (await self.session.execute(stmt)).one()
        return float(avg_rating or 0), int(total or 0)
