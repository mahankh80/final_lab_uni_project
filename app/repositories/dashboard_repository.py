from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import BookingStatus, PaymentRecordStatus, UserRole
from app.models.booking import Booking
from app.models.payment import Payment
from app.models.provider_profile import ProviderProfile
from app.models.role import Role, UserRole
from app.models.service import Service
from app.models.user import User
from app.schemas.dashboard import (
    AdminDashboardStats,
    BookingStatusCount,
    ProviderDashboardStats,
    RoleCount,
    TopProviderItem,
    TopServiceItem,
)


class DashboardRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def count_users(self) -> int:
        stmt = select(func.count()).select_from(User).where(User.deleted_at.is_(None))
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_users_by_role(self) -> list[RoleCount]:
        stmt = (
            select(Role.name, func.count(UserRole.user_id))
            .join(UserRole, UserRole.role_id == Role.id)
            .join(User, User.id == UserRole.user_id)
            .where(User.deleted_at.is_(None))
            .group_by(Role.name)
            .order_by(Role.name)
        )
        rows = (await self.session.execute(stmt)).all()
        return [RoleCount(role=row[0], count=int(row[1])) for row in rows]

    async def count_services(self, *, only_active: bool | None = None) -> int:
        stmt = select(func.count()).select_from(Service).where(Service.deleted_at.is_(None))
        if only_active is True:
            stmt = stmt.where(Service.is_active.is_(True))
        if only_active is False:
            stmt = stmt.where(Service.is_active.is_(False))
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_bookings(self) -> int:
        stmt = select(func.count()).select_from(Booking)
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_bookings_by_status(self) -> list[BookingStatusCount]:
        stmt = (
            select(Booking.booking_status, func.count())
            .group_by(Booking.booking_status)
            .order_by(Booking.booking_status)
        )
        rows = (await self.session.execute(stmt)).all()
        return [BookingStatusCount(status=row[0], count=int(row[1])) for row in rows]

    async def total_revenue(self, *, provider_id: UUID | None = None) -> Decimal:
        stmt = (
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(Payment.status == PaymentRecordStatus.COMPLETED.value)
        )
        if provider_id is not None:
            stmt = stmt.join(Booking, Booking.id == Payment.booking_id).where(
                Booking.provider_id == provider_id
            )
        result = (await self.session.execute(stmt)).scalar_one()
        return Decimal(str(result))

    async def count_payments(self, *, provider_id: UUID | None = None) -> int:
        stmt = select(func.count()).select_from(Payment).where(
            Payment.status == PaymentRecordStatus.COMPLETED.value
        )
        if provider_id is not None:
            stmt = stmt.join(Booking, Booking.id == Payment.booking_id).where(
                Booking.provider_id == provider_id
            )
        return int((await self.session.execute(stmt)).scalar_one())

    async def top_providers(self, limit: int = 5) -> list[TopProviderItem]:
        stmt = (
            select(
                ProviderProfile.id,
                ProviderProfile.display_name,
                func.count(Booking.id),
                func.coalesce(func.sum(Payment.amount), 0),
            )
            .join(Booking, Booking.provider_id == ProviderProfile.id)
            .outerjoin(Payment, Payment.booking_id == Booking.id)
            .where(Payment.status == PaymentRecordStatus.COMPLETED.value)
            .group_by(ProviderProfile.id, ProviderProfile.display_name)
            .order_by(func.count(Booking.id).desc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            TopProviderItem(
                provider_id=row[0],
                display_name=row[1],
                booking_count=int(row[2]),
                revenue=Decimal(str(row[3])),
            )
            for row in rows
        ]

    async def top_services(self, limit: int = 5) -> list[TopServiceItem]:
        stmt = (
            select(
                Service.id,
                Service.title,
                Service.total_bookings,
                Service.average_rating,
            )
            .where(Service.deleted_at.is_(None))
            .order_by(Service.total_bookings.desc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            TopServiceItem(
                service_id=row[0],
                title=row[1],
                booking_count=int(row[2]),
                average_rating=Decimal(str(row[3])),
            )
            for row in rows
        ]

    async def provider_booking_counts(self, provider_id: UUID) -> dict[str, int]:
        stmt = (
            select(Booking.booking_status, func.count())
            .where(Booking.provider_id == provider_id)
            .group_by(Booking.booking_status)
        )
        rows = (await self.session.execute(stmt)).all()
        return {row[0]: int(row[1]) for row in rows}

    async def provider_upcoming_reservations(self, provider_id: UUID) -> int:
        from datetime import UTC, datetime

        from app.models.time_slot import TimeSlot

        now = datetime.now(UTC)
        stmt = (
            select(func.count())
            .select_from(Booking)
            .join(TimeSlot, TimeSlot.id == Booking.slot_id)
            .where(Booking.provider_id == provider_id)
            .where(Booking.booking_status == BookingStatus.CONFIRMED.value)
            .where(TimeSlot.start_datetime > now)
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def provider_average_rating(self, provider_id: UUID) -> tuple[Decimal, int]:
        from app.models.review import Review

        stmt = (
            select(func.avg(Review.rating), func.count())
            .where(Review.provider_id == provider_id)
            .where(Review.is_visible.is_(True))
            .where(Review.deleted_at.is_(None))
        )
        avg_rating, total = (await self.session.execute(stmt)).one()
        return Decimal(str(avg_rating or 0)).quantize(Decimal("0.01")), int(total or 0)
