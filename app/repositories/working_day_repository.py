from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.working_day import WorkingDay
from app.models.working_period import WorkingPeriod
from app.repositories.base import BaseRepository


class WorkingDayRepository(BaseRepository[WorkingDay]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, WorkingDay)

    async def get_by_provider_and_weekday(
        self,
        provider_id: UUID,
        weekday: int,
    ) -> WorkingDay | None:
        stmt = (
            select(WorkingDay)
            .where(WorkingDay.provider_id == provider_id)
            .where(WorkingDay.weekday == weekday)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_periods(self, working_day_id: UUID) -> WorkingDay | None:
        stmt = (
            select(WorkingDay)
            .options(selectinload(WorkingDay.periods))
            .where(WorkingDay.id == working_day_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_provider(self, provider_id: UUID) -> list[WorkingDay]:
        stmt = (
            select(WorkingDay)
            .options(selectinload(WorkingDay.periods))
            .where(WorkingDay.provider_id == provider_id)
            .order_by(WorkingDay.weekday.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def list_active_by_provider(self, provider_id: UUID) -> list[WorkingDay]:
        stmt = (
            select(WorkingDay)
            .options(selectinload(WorkingDay.periods))
            .where(WorkingDay.provider_id == provider_id)
            .where(WorkingDay.is_active.is_(True))
            .order_by(WorkingDay.weekday.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())
