from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import SlotStatus
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.repositories.base import BaseRepository


@dataclass(frozen=True)
class SlotCalendarFilters:
    provider_id: UUID | None = None
    service_id: UUID | None = None
    start_datetime: datetime | None = None
    end_datetime: datetime | None = None
    status: SlotStatus | None = None
    only_bookable: bool = False
    only_active: bool = True


class TimeSlotRepository(BaseRepository[TimeSlot]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TimeSlot)

    def _base_query(self) -> Select[tuple[TimeSlot]]:
        return select(TimeSlot).options(
            selectinload(TimeSlot.service),
            selectinload(TimeSlot.provider).selectinload(ProviderProfile.user),
        )

    def _apply_filters(self, stmt: Select, filters: SlotCalendarFilters) -> Select:
        conditions = []

        if filters.provider_id is not None:
            conditions.append(TimeSlot.provider_id == filters.provider_id)
        if filters.service_id is not None:
            conditions.append(TimeSlot.service_id == filters.service_id)
        if filters.start_datetime is not None:
            conditions.append(TimeSlot.start_datetime >= filters.start_datetime)
        if filters.end_datetime is not None:
            conditions.append(TimeSlot.start_datetime <= filters.end_datetime)
        if filters.status is not None:
            conditions.append(TimeSlot.status == filters.status.value)
        if filters.only_active:
            conditions.append(TimeSlot.is_active.is_(True))
        if filters.only_bookable:
            conditions.append(TimeSlot.status == SlotStatus.AVAILABLE.value)
            conditions.append(TimeSlot.is_active.is_(True))

        if conditions:
            stmt = stmt.where(and_(*conditions))
        return stmt

    async def list_calendar(
        self,
        filters: SlotCalendarFilters,
        *,
        offset: int = 0,
        limit: int = 500,
    ) -> tuple[list[TimeSlot], int]:
        base_stmt = self._apply_filters(self._base_query(), filters)
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int((await self.session.execute(count_stmt)).scalar_one())

        result_stmt = (
            base_stmt.order_by(TimeSlot.start_datetime.asc(), TimeSlot.id.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(result_stmt)
        return list(result.scalars().unique().all()), total

    async def get_by_id_with_relations(self, slot_id: UUID) -> TimeSlot | None:
        stmt = self._base_query().where(TimeSlot.id == slot_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_for_update(self, slot_id: UUID) -> TimeSlot | None:
        stmt = (
            select(TimeSlot)
            .options(
                selectinload(TimeSlot.service),
                selectinload(TimeSlot.provider),
            )
            .where(TimeSlot.id == slot_id)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_next_available(
        self,
        *,
        service_id: UUID,
        provider_id: UUID,
        after: datetime,
    ) -> TimeSlot | None:
        stmt = (
            self._base_query()
            .where(TimeSlot.service_id == service_id)
            .where(TimeSlot.provider_id == provider_id)
            .where(TimeSlot.status == SlotStatus.AVAILABLE.value)
            .where(TimeSlot.is_active.is_(True))
            .where(TimeSlot.end_datetime > after)
            .order_by(TimeSlot.start_datetime.asc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_overlapping(
        self,
        *,
        provider_id: UUID,
        start_datetime: datetime,
        end_datetime: datetime,
        exclude_slot_id: UUID | None = None,
    ) -> TimeSlot | None:
        stmt = (
            select(TimeSlot)
            .where(TimeSlot.provider_id == provider_id)
            .where(TimeSlot.status != SlotStatus.EXPIRED.value)
            .where(TimeSlot.start_datetime < end_datetime)
            .where(TimeSlot.end_datetime > start_datetime)
        )
        if exclude_slot_id is not None:
            stmt = stmt.where(TimeSlot.id != exclude_slot_id)
        result = await self.session.execute(stmt.limit(1))
        return result.scalar_one_or_none()

    async def bulk_create(self, slots: list[TimeSlot]) -> int:
        if not slots:
            return 0
        self.session.add_all(slots)
        await self.session.flush()
        return len(slots)

    async def expire_past_available(self, *, now: datetime) -> int:
        stmt = (
            update(TimeSlot)
            .where(TimeSlot.end_datetime < now)
            .where(TimeSlot.status == SlotStatus.AVAILABLE.value)
            .values(status=SlotStatus.EXPIRED.value)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.session.execute(stmt)
        return int(result.rowcount or 0)

    async def expire_past_blocked(self, *, now: datetime) -> int:
        stmt = (
            update(TimeSlot)
            .where(TimeSlot.end_datetime < now)
            .where(TimeSlot.status == SlotStatus.BLOCKED.value)
            .values(status=SlotStatus.EXPIRED.value)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.session.execute(stmt)
        return int(result.rowcount or 0)
