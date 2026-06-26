from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.service_category import ServiceCategory
from app.repositories.base import BaseRepository


class ServiceCategoryRepository(BaseRepository[ServiceCategory]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ServiceCategory)

    async def get_active_by_id(self, category_id: UUID) -> ServiceCategory | None:
        stmt = (
            select(ServiceCategory)
            .where(ServiceCategory.id == category_id)
            .where(ServiceCategory.is_active.is_(True))
            .where(ServiceCategory.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_including_inactive(self, category_id: UUID) -> ServiceCategory | None:
        stmt = (
            select(ServiceCategory)
            .where(ServiceCategory.id == category_id)
            .where(ServiceCategory.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_active(self) -> list[ServiceCategory]:
        stmt = (
            select(ServiceCategory)
            .where(ServiceCategory.is_active.is_(True))
            .where(ServiceCategory.deleted_at.is_(None))
            .order_by(ServiceCategory.title.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all(self, *, include_inactive: bool = True) -> list[ServiceCategory]:
        stmt = select(ServiceCategory).where(ServiceCategory.deleted_at.is_(None))
        if not include_inactive:
            stmt = stmt.where(ServiceCategory.is_active.is_(True))
        stmt = stmt.order_by(ServiceCategory.title.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
