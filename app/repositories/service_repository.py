from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import ServiceSortOption
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.service_category import ServiceCategory
from app.repositories.base import BaseRepository


@dataclass(frozen=True)
class ServiceSearchFilters:
    title: str | None = None
    category_id: UUID | None = None
    provider_id: UUID | None = None
    provider_name: str | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    min_rating: Decimal | None = None
    max_duration: int | None = None
    only_active: bool = True
    include_deleted: bool = False
    owner_provider_id: UUID | None = None


class ServiceRepository(BaseRepository[Service]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Service)

    def _base_query(self) -> Select[tuple[Service]]:
        return select(Service).options(
            selectinload(Service.category),
            selectinload(Service.provider).selectinload(ProviderProfile.user),
        )

    def _apply_filters(self, stmt: Select, filters: ServiceSearchFilters) -> Select:
        conditions = []

        if not filters.include_deleted:
            conditions.append(Service.deleted_at.is_(None))

        if filters.only_active:
            conditions.append(Service.is_active.is_(True))

        if filters.owner_provider_id is not None:
            conditions.append(Service.provider_id == filters.owner_provider_id)

        if filters.category_id is not None:
            conditions.append(Service.category_id == filters.category_id)

        if filters.provider_id is not None:
            conditions.append(Service.provider_id == filters.provider_id)

        if filters.provider_name:
            stmt = stmt.join(Service.provider)
            conditions.append(ProviderProfile.display_name.ilike(f"%{filters.provider_name.strip()}%"))

        if filters.title:
            conditions.append(Service.title.ilike(f"%{filters.title.strip()}%"))

        if filters.min_price is not None:
            conditions.append(Service.price >= filters.min_price)

        if filters.max_price is not None:
            conditions.append(Service.price <= filters.max_price)

        if filters.min_rating is not None:
            conditions.append(Service.average_rating >= filters.min_rating)

        if filters.max_duration is not None:
            conditions.append(Service.duration_minutes <= filters.max_duration)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        return stmt

    def _apply_sorting(self, stmt: Select, sort_by: ServiceSortOption) -> Select:
        sort_map = {
            ServiceSortOption.NEWEST: Service.created_at.desc(),
            ServiceSortOption.OLDEST: Service.created_at.asc(),
            ServiceSortOption.PRICE_ASC: Service.price.asc(),
            ServiceSortOption.PRICE_DESC: Service.price.desc(),
            ServiceSortOption.MOST_BOOKED: Service.total_bookings.desc(),
            ServiceSortOption.HIGHEST_RATED: Service.average_rating.desc(),
        }
        return stmt.order_by(sort_map[sort_by], Service.id.asc())

    async def search(
        self,
        filters: ServiceSearchFilters,
        *,
        sort_by: ServiceSortOption,
        offset: int,
        limit: int,
    ) -> tuple[list[Service], int]:
        base_stmt = self._apply_filters(self._base_query(), filters)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int((await self.session.execute(count_stmt)).scalar_one())

        result_stmt = self._apply_sorting(base_stmt, sort_by).offset(offset).limit(limit)
        result = await self.session.execute(result_stmt)
        return list(result.scalars().unique().all()), total

    async def get_by_id_with_relations(self, service_id: UUID) -> Service | None:
        stmt = self._base_query().where(Service.id == service_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Service | None:
        stmt = self._base_query().where(Service.slug == slug).where(Service.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def slug_exists(self, slug: str, *, exclude_id: UUID | None = None) -> bool:
        stmt = select(Service.id).where(Service.slug == slug).where(Service.deleted_at.is_(None))
        if exclude_id is not None:
            stmt = stmt.where(Service.id != exclude_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def title_exists_for_provider(
        self,
        provider_id: UUID,
        title: str,
        *,
        exclude_id: UUID | None = None,
    ) -> bool:
        stmt = (
            select(Service.id)
            .where(Service.provider_id == provider_id)
            .where(func.lower(Service.title) == title.strip().lower())
            .where(Service.deleted_at.is_(None))
        )
        if exclude_id is not None:
            stmt = stmt.where(Service.id != exclude_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def generate_unique_slug(self, base_slug: str, *, exclude_id: UUID | None = None) -> str:
        slug = base_slug
        counter = 1
        while await self.slug_exists(slug, exclude_id=exclude_id):
            slug = f"{base_slug}-{counter}"
            counter += 1
        return slug
