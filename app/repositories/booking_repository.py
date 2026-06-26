from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import BookingSortOption, BookingStatus, PaymentStatus
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.repositories.base import BaseRepository


@dataclass(frozen=True)
class BookingSearchFilters:
    customer_id: UUID | None = None
    provider_id: UUID | None = None
    service_id: UUID | None = None
    booking_status: BookingStatus | None = None
    payment_status: PaymentStatus | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


# Statuses that block a slot from being rebooked
_ACTIVE_SLOT_BOOKING_STATUSES = (
    BookingStatus.PENDING.value,
    BookingStatus.CONFIRMED.value,
    BookingStatus.COMPLETED.value,
    BookingStatus.NO_SHOW.value,
)


class BookingRepository(BaseRepository[Booking]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Booking)

    def _base_query(self) -> Select[tuple[Booking]]:
        return select(Booking).options(
            selectinload(Booking.customer).selectinload(CustomerProfile.user),
            selectinload(Booking.provider).selectinload(ProviderProfile.user),
            selectinload(Booking.service),
            selectinload(Booking.slot),
        )

    def _apply_filters(self, stmt: Select, filters: BookingSearchFilters) -> Select:
        conditions = []

        if filters.customer_id is not None:
            conditions.append(Booking.customer_id == filters.customer_id)
        if filters.provider_id is not None:
            conditions.append(Booking.provider_id == filters.provider_id)
        if filters.service_id is not None:
            conditions.append(Booking.service_id == filters.service_id)
        if filters.booking_status is not None:
            conditions.append(Booking.booking_status == filters.booking_status.value)
        if filters.payment_status is not None:
            conditions.append(Booking.payment_status == filters.payment_status.value)
        if filters.start_date is not None:
            conditions.append(Booking.slot.has(TimeSlot.start_datetime >= filters.start_date))
        if filters.end_date is not None:
            conditions.append(Booking.slot.has(TimeSlot.start_datetime <= filters.end_date))

        if conditions:
            stmt = stmt.where(and_(*conditions))
        return stmt

    def _apply_sorting(self, stmt: Select, sort_by: BookingSortOption) -> Select:
        if sort_by == BookingSortOption.SLOT_START_ASC:
            return stmt.join(Booking.slot).order_by(TimeSlot.start_datetime.asc(), Booking.id.asc())
        if sort_by == BookingSortOption.SLOT_START_DESC:
            return stmt.join(Booking.slot).order_by(TimeSlot.start_datetime.desc(), Booking.id.asc())
        if sort_by == BookingSortOption.OLDEST:
            return stmt.order_by(Booking.created_at.asc(), Booking.id.asc())
        return stmt.order_by(Booking.created_at.desc(), Booking.id.asc())

    async def search(
        self,
        filters: BookingSearchFilters,
        *,
        sort_by: BookingSortOption,
        offset: int,
        limit: int,
    ) -> tuple[list[Booking], int]:
        base_stmt = self._apply_filters(self._base_query(), filters)
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int((await self.session.execute(count_stmt)).scalar_one())

        result_stmt = self._apply_sorting(base_stmt, sort_by).offset(offset).limit(limit)
        result = await self.session.execute(result_stmt)
        return list(result.scalars().unique().all()), total

    async def get_by_id_with_relations(self, booking_id: UUID) -> Booking | None:
        stmt = self._base_query().where(Booking.id == booking_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_for_update(self, booking_id: UUID) -> Booking | None:
        stmt = (
            self._base_query()
            .where(Booking.id == booking_id)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slot_id(self, slot_id: UUID) -> Booking | None:
        """Return a booking that currently holds the slot (excludes cancelled/rejected)."""
        stmt = self._base_query().where(
            Booking.slot_id == slot_id,
            Booking.booking_status.in_(_ACTIVE_SLOT_BOOKING_STATUSES),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def booking_number_exists(self, booking_number: str) -> bool:
        stmt = select(Booking.id).where(Booking.booking_number == booking_number)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def generate_unique_booking_number(self) -> str:
        from app.utils.booking_number import generate_booking_number

        number = generate_booking_number()
        while await self.booking_number_exists(number):
            number = generate_booking_number()
        return number
