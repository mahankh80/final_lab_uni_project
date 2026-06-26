from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.review import Review
from app.repositories.base import BaseRepository


class ReviewRepository(BaseRepository[Review]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Review)

    async def get_by_booking_id(self, booking_id: UUID) -> Review | None:
        stmt = (
            select(Review)
            .where(Review.booking_id == booking_id)
            .where(Review.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_relations(self, review_id: UUID) -> Review | None:
        stmt = (
            select(Review)
            .options(
                selectinload(Review.customer),
                selectinload(Review.service),
            )
            .where(Review.id == review_id)
            .where(Review.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_service(
        self,
        service_id: UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Review], int]:
        filters = [
            Review.service_id == service_id,
            Review.is_visible.is_(True),
            Review.deleted_at.is_(None),
        ]

        count_stmt = select(func.count()).select_from(Review).where(*filters)
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(Review)
            .options(
                selectinload(Review.customer),
                selectinload(Review.service),
            )
            .where(*filters)
            .order_by(Review.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def list_by_customer(
        self,
        customer_id: UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Review], int]:
        filters = [Review.customer_id == customer_id, Review.deleted_at.is_(None)]

        count_stmt = select(func.count()).select_from(Review).where(*filters)
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(Review)
            .options(
                selectinload(Review.customer),
                selectinload(Review.service),
            )
            .where(*filters)
            .order_by(Review.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def list_by_provider(
        self,
        provider_id: UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Review], int]:
        filters = [Review.provider_id == provider_id, Review.deleted_at.is_(None)]

        count_stmt = select(func.count()).select_from(Review).where(*filters)
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = (
            select(Review)
            .options(
                selectinload(Review.customer),
                selectinload(Review.service),
            )
            .where(*filters)
            .order_by(Review.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total
