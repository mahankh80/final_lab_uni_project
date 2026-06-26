"""Seed demo users, services, schedule, and slots for university presentation.

Usage:
    python scripts/seed_demo_data.py

Requires migrations applied: alembic upgrade head
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Allow running as: python scripts/seed_demo_data.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.core.enums import BookingStatus, PaymentStatus, SlotStatus, UserRole, Weekday
from app.core.security import get_password_hash
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.service_category import ServiceCategory
from app.models.time_slot import TimeSlot
from app.models.user import User
from app.models.working_day import WorkingDay
from app.models.working_period import WorkingPeriod
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.utils.booking_number import generate_booking_number
from app.utils.slot_generator import generate_period_slots

DEMO_PASSWORD = "Demo1234!"
DEMO_USERS = {
    "admin": "admin@example.com",
    "provider": "provider@example.com",
    "customer": "customer@example.com",
}


async def _get_or_create_user(
    session,
    *,
    email: str,
    full_name: str,
    role: UserRole,
    profile_factory,
) -> User:
    user_repo = UserRepository(session)
    role_repo = RoleRepository(session)

    existing = await user_repo.get_by_email_with_profiles(email)
    if existing is not None:
        print(f"  [ok] User exists: {email}")
        return existing

    role_record = await role_repo.get_by_name(role)
    if role_record is None:
        raise RuntimeError(f"Role '{role.value}' not found. Run migrations first.")

    user = User(
        email=email,
        full_name=full_name,
        password_hash=get_password_hash(DEMO_PASSWORD),
        is_active=True,
        is_verified=True,
    )
    await user_repo.add(user)
    profile = profile_factory(user)
    session.add(profile)
    await user_repo.assign_role(user, role_record)
    await session.flush()
    print(f"  [+] Created user: {email} ({role.value})")
    return await user_repo.get_by_email_with_profiles(email)  # type: ignore[return-value]


async def _ensure_demo_service(session, provider: ProviderProfile) -> Service:
    stmt = (
        select(Service)
        .where(Service.provider_id == provider.id)
        .where(Service.deleted_at.is_(None))
        .limit(1)
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        print(f"  [ok] Service exists: {existing.slug}")
        return existing

    category = (
        await session.execute(
            select(ServiceCategory)
            .where(ServiceCategory.is_active.is_(True))
            .where(ServiceCategory.deleted_at.is_(None))
            .limit(1)
        )
    ).scalar_one_or_none()
    if category is None:
        raise RuntimeError("No active categories found. Run migrations first.")

    service = Service(
        provider_id=provider.id,
        category_id=category.id,
        title="مشاوره آنلاین",
        slug="online-consultation-demo",
        short_description="جلسه مشاوره ۶۰ دقیقه‌ای برای ارائه دمو",
        full_description="این خدمت برای نمایش جریان رزرو در ارائه دانشگاهی ایجاد شده است.",
        price=Decimal("150000.00"),
        duration_minutes=60,
        currency="IRR",
        is_active=True,
    )
    session.add(service)
    await session.flush()
    print(f"  [+] Created service: {service.slug}")
    return service


async def _ensure_schedule(session, provider: ProviderProfile) -> None:
    stmt = select(WorkingDay).where(WorkingDay.provider_id == provider.id)
    existing = list((await session.execute(stmt)).scalars().all())
    if existing:
        print(f"  [ok] Schedule exists ({len(existing)} days)")
        return

    for weekday in (Weekday.MONDAY, Weekday.TUESDAY, Weekday.WEDNESDAY, Weekday.THURSDAY, Weekday.FRIDAY):
        day = WorkingDay(provider_id=provider.id, weekday=int(weekday), is_active=True)
        session.add(day)
        await session.flush()
        session.add(
            WorkingPeriod(
                working_day_id=day.id,
                start_time=time(9, 0),
                end_time=time(17, 0),
            )
        )
    await session.flush()
    print("  [+] Created weekday schedule (Mon-Fri 09:00-17:00)")


async def _ensure_slots(session, provider: ProviderProfile, service: Service) -> list[TimeSlot]:
    start = date.today()
    end = start + timedelta(days=14)
    now = datetime.now(UTC)

    stmt = (
        select(TimeSlot)
        .where(TimeSlot.service_id == service.id)
        .where(TimeSlot.start_datetime >= datetime.combine(start, time.min, tzinfo=UTC))
        .where(TimeSlot.status == SlotStatus.AVAILABLE.value)
    )
    existing = list((await session.execute(stmt)).scalars().all())
    if len(existing) >= 5:
        print(f"  [ok] Slots exist ({len(existing)} available)")
        return existing

    working_days = list(
        (
            await session.execute(
                select(WorkingDay)
                .where(WorkingDay.provider_id == provider.id)
                .options(selectinload(WorkingDay.periods))
            )
        ).scalars().all()
    )
    day_map = {day.weekday: day for day in working_days}
    generated: list[TimeSlot] = []
    current = start

    while current <= end:
        working_day = day_map.get(current.weekday())
        if working_day is not None:
            for period in working_day.periods:
                for start_dt, end_dt in generate_period_slots(
                    slot_date=current,
                    period_start=period.start_time,
                    period_end=period.end_time,
                    break_start=period.break_start,
                    break_end=period.break_end,
                    duration_minutes=service.duration_minutes,
                    timezone=provider.timezone,
                    now=now,
                ):
                    slot = TimeSlot(
                        provider_id=provider.id,
                        service_id=service.id,
                        start_datetime=start_dt,
                        end_datetime=end_dt,
                        duration_minutes=service.duration_minutes,
                        status=SlotStatus.AVAILABLE.value,
                        is_active=True,
                    )
                    session.add(slot)
                    generated.append(slot)
        current += timedelta(days=1)

    await session.flush()
    print(f"  [+] Generated {len(generated)} slots")
    return generated


async def _ensure_sample_booking(
    session,
    customer: CustomerProfile,
    provider: ProviderProfile,
    service: Service,
    slots: list[TimeSlot],
) -> None:
    stmt = select(Booking.id).where(Booking.customer_id == customer.id).limit(1)
    if (await session.execute(stmt)).scalar_one_or_none() is not None:
        print("  [ok] Sample booking exists")
        return

    future_slots = [s for s in slots if s.start_datetime > datetime.now(UTC)]
    if not future_slots:
        print("  [!] No future slots for sample booking")
        return

    slot = future_slots[0]
    slot.mark_booked()
    booking = Booking(
        booking_number=generate_booking_number(),
        customer_id=customer.id,
        provider_id=provider.id,
        service_id=service.id,
        slot_id=slot.id,
        booking_status=BookingStatus.PENDING.value,
        payment_status=PaymentStatus.UNPAID.value,
        booking_price=service.price,
        notes="رزرو نمونه برای دمو",
    )
    session.add(booking)
    await session.flush()
    print(f"  [+] Created pending booking: {booking.booking_number}")


async def seed() -> None:
    print("Seeding demo data...")
    async with AsyncSessionLocal() as session:
        try:
            admin = await _get_or_create_user(
                session,
                email=DEMO_USERS["admin"],
                full_name="مدیر سیستم",
                role=UserRole.ADMIN,
                profile_factory=lambda u: CustomerProfile(user_id=u.id, display_name="مدیر سیستم"),
            )
            provider_user = await _get_or_create_user(
                session,
                email=DEMO_USERS["provider"],
                full_name="ارائه‌دهنده دمو",
                role=UserRole.PROVIDER,
                profile_factory=lambda u: ProviderProfile(
                    user_id=u.id,
                    display_name="ارائه‌دهنده دمو",
                    bio="ارائه‌دهنده نمونه برای ارائه دانشگاهی",
                    timezone="Asia/Tehran",
                ),
            )
            customer_user = await _get_or_create_user(
                session,
                email=DEMO_USERS["customer"],
                full_name="مشتری دمو",
                role=UserRole.CUSTOMER,
                profile_factory=lambda u: CustomerProfile(user_id=u.id, display_name="مشتری دمو"),
            )

            provider = provider_user.provider_profile
            customer = customer_user.customer_profile
            if provider is None or customer is None:
                raise RuntimeError("Demo profiles were not created correctly.")

            service = await _ensure_demo_service(session, provider)
            await _ensure_schedule(session, provider)
            slots = await _ensure_slots(session, provider, service)
            await _ensure_sample_booking(session, customer, provider, service, slots)

            await session.commit()
            print("\nDemo seed complete!")
            print("\nLogin credentials (password for all): Demo1234!")
            for role, email in DEMO_USERS.items():
                print(f"  {role:10} -> {email}")
        except Exception:
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed())
