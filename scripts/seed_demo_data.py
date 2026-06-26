"""Seed rich demo data for dashboards, charts, and product presentations.

Usage:
    python scripts/seed_demo_data.py

Requires migrations applied: alembic upgrade head
"""

from __future__ import annotations

import asyncio
import random
import secrets
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.core.enums import (
    BookingStatus,
    PaymentMethod,
    PaymentRecordStatus,
    PaymentStatus,
    SlotStatus,
    UserRole,
    Weekday,
)
from app.core.security import get_password_hash
from app.models.booking import Booking
from app.models.customer_profile import CustomerProfile
from app.models.payment import Payment
from app.models.provider_profile import ProviderProfile
from app.models.review import Review
from app.models.service import Service
from app.models.service_category import ServiceCategory
from app.models.time_slot import TimeSlot
from app.models.user import User
from app.models.working_day import WorkingDay
from app.models.working_period import WorkingPeriod
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.utils.slot_generator import generate_period_slots

DEMO_PASSWORD = "Demo1234!"
SEED_MARKER = "[seed:v2]"
ENRICHED_BOOKING_TARGET = 90
HISTORY_DAYS = 30
FUTURE_DAYS = 14
TEHRAN = ZoneInfo("Asia/Tehran")

DEMO_USERS = {
    "admin": "admin@example.com",
    "provider": "provider@example.com",
    "customer": "customer@example.com",
}

CUSTOMER_ACCOUNTS = [
    ("customer@example.com", "مشتری دمو"),
    ("sara.mohammadi@example.com", "سارا محمدی"),
    ("ali.rezaei@example.com", "علی رضایی"),
    ("maryam.hosseini@example.com", "مریم حسینی"),
    ("reza.karimi@example.com", "رضا کریمی"),
    ("fateme.ahmadi@example.com", "فاطمه احمدی"),
    ("amir.nouri@example.com", "امیر نوری"),
    ("zahra.sadeghi@example.com", "زهرا صادقی"),
    ("hossein.moradi@example.com", "حسین مرادی"),
    ("narges.ghasemi@example.com", "نرگس قاسمی"),
]

REVIEW_COMMENTS = [
    "خدمات عالی بود، حتماً دوباره رزرو می‌کنم.",
    "برخورد حرفه‌ای و وقت‌شناسی خوب.",
    "کیفیت کار فراتر از انتظارم بود.",
    "محیط مناسب و برخورد محترمانه.",
    "نتیجه کار رضایت‌بخش بود.",
    "پیشنهاد می‌کنم برای همه مناسب است.",
    "تجربه خوبی بود، فقط کمی تأخیر داشت.",
    "قیمت مناسب نسبت به کیفیت خدمات.",
]


@dataclass(frozen=True)
class ServiceSeed:
    slug: str
    title: str
    category_slug: str
    short_description: str
    full_description: str
    price: int
    duration_minutes: int


@dataclass(frozen=True)
class ProviderSeed:
    email: str
    full_name: str
    display_name: str
    bio: str
    address: str
    services: tuple[ServiceSeed, ...]


PROVIDER_ACCOUNTS: tuple[ProviderSeed, ...] = (
    ProviderSeed(
        email="provider@example.com",
        full_name="دکتر سینا مرادی",
        display_name="کلینیک سلامت نوین",
        bio="مرکز تخصصی مشاوره سلامت، تغذیه و روانشناسی با بیش از ۵ سال سابقه فعالیت.",
        address="تهران، ونک، خیابان ملاصدرا",
        services=(
            ServiceSeed(
                slug="online-consultation-demo",
                title="مشاوره آنلاین سلامت",
                category_slug="health-wellness",
                short_description="جلسه آنلاین ۶۰ دقیقه‌ای با پزشک عمومی",
                full_description="مشاوره آنلاین برای بررسی علائم، تفسیر آزمایش و راهنمایی درمانی اولیه.",
                price=150_000,
                duration_minutes=60,
            ),
            ServiceSeed(
                slug="in-person-checkup",
                title="ویزیت حضوری",
                category_slug="health-wellness",
                short_description="معاینه حضوری در کلینیک",
                full_description="ویزیت حضوری شامل معاینه، ثبت پرونده و ارائه نسخه در صورت نیاز.",
                price=350_000,
                duration_minutes=45,
            ),
            ServiceSeed(
                slug="nutrition-plan",
                title="برنامه غذایی شخصی",
                category_slug="health-wellness",
                short_description="طراحی رژیم اختصاصی ۹۰ دقیقه‌ای",
                full_description="طراحی برنامه غذایی متناسب با هدف کاهش، افزایش یا تثبیت وزن.",
                price=280_000,
                duration_minutes=90,
            ),
            ServiceSeed(
                slug="psychology-session",
                title="جلسه مشاوره روانشناسی",
                category_slug="health-wellness",
                short_description="مشاوره فردی با روانشناس",
                full_description="جلسه محرمانه مشاوره روانشناسی برای مدیریت استرس، اضطراب و روابط.",
                price=420_000,
                duration_minutes=60,
            ),
        ),
    ),
    ProviderSeed(
        email="beauty.parsian@example.com",
        full_name="مینا پارسیان",
        display_name="سالن زیبایی پارسیان",
        bio="ارائه خدمات تخصصی آرایش، پوست و مو با تیم حرفه‌ای.",
        address="تهران، سعادت‌آباد، میدان کاج",
        services=(
            ServiceSeed(
                slug="hair-styling",
                title="کوتاهی و استایل مو",
                category_slug="beauty-personal-care",
                short_description="خدمات تخصصی مو برای خانم‌ها و آقایان",
                full_description="شستشو، کوتاهی، براشینگ و استایل حرفه‌ای مو.",
                price=250_000,
                duration_minutes=60,
            ),
            ServiceSeed(
                slug="manicure-pedicure",
                title="مانیکور و پدیکور",
                category_slug="beauty-personal-care",
                short_description="مراقبت کامل ناخن دست و پا",
                full_description="مانیکور و پدیکور تخصصی همراه با مراقبت پوست دست و پا.",
                price=180_000,
                duration_minutes=90,
            ),
            ServiceSeed(
                slug="bridal-makeup",
                title="میکاپ عروس",
                category_slug="beauty-personal-care",
                short_description="آرایش حرفه‌ای مراسم عروسی",
                full_description="میکاپ عروس همراه با مشاوره استایل و تست آرایش.",
                price=1_500_000,
                duration_minutes=180,
            ),
            ServiceSeed(
                slug="facial-treatment",
                title="فیشیال تخصصی پوست",
                category_slug="beauty-personal-care",
                short_description="پاکسازی و جوانسازی پوست صورت",
                full_description="فیشیال عمیق، ماساژ صورت و ماسک تخصصی متناسب با نوع پوست.",
                price=320_000,
                duration_minutes=75,
            ),
        ),
    ),
    ProviderSeed(
        email="academy.skill@example.com",
        full_name="امیرحسین دانش",
        display_name="آکادمی مهارت برتر",
        bio="آموزش خصوصی و نیمه‌خصوصی برای دانش‌آموزان و دانشجویان.",
        address="تهران، پاسداران، بوستان هفتم",
        services=(
            ServiceSeed(
                slug="private-math",
                title="کلاس خصوصی ریاضی",
                category_slug="education-tutoring",
                short_description="تدریس خصوصی ریاضی دبیرستان و کنکور",
                full_description="آموزش مفهومی ریاضی با تمرین و آزمون مرحله‌ای.",
                price=200_000,
                duration_minutes=90,
            ),
            ServiceSeed(
                slug="konkur-consult",
                title="مشاوره کنکور",
                category_slug="education-tutoring",
                short_description="برنامه‌ریزی و مشاوره تحصیلی",
                full_description="تدوین برنامه مطالعه، تحلیل آزمون و رفع اشکال استراتژیک.",
                price=350_000,
                duration_minutes=60,
            ),
            ServiceSeed(
                slug="english-private",
                title="آموزش زبان انگلیسی",
                category_slug="education-tutoring",
                short_description="کلاس خصوصی مکالمه و گرامر",
                full_description="آموزش زبان انگلیسی عمومی و آیلتس با تمرکز بر مکالمه.",
                price=220_000,
                duration_minutes=60,
            ),
        ),
    ),
    ProviderSeed(
        email="home.arya@example.com",
        full_name="مجید آریا",
        display_name="خدمات منزل آریا",
        bio="ارائه خدمات نظافت، تعمیرات و سرویس دوره‌ای لوازم خانگی.",
        address="تهران، شهرک غرب، فاز ۳",
        services=(
            ServiceSeed(
                slug="home-cleaning",
                title="نظافت منزل",
                category_slug="home-services",
                short_description="نظافت کامل واحد مسکونی",
                full_description="نظافت راه پله، آشپزخانه، سرویس‌ها و اتاق‌ها با مواد استاندارد.",
                price=450_000,
                duration_minutes=180,
            ),
            ServiceSeed(
                slug="appliance-repair",
                title="تعمیر لوازم خانگی",
                category_slug="home-services",
                short_description="عیب‌یابی و تعمیر یخچال، لباسشویی و ...",
                full_description="تعمیر تخصصی لوازم خانگی همراه با گارانتی کوتاه‌مدت خدمات.",
                price=300_000,
                duration_minutes=120,
            ),
            ServiceSeed(
                slug="ac-service",
                title="سرویس کولر گازی",
                category_slug="home-services",
                short_description="شستشو و سرویس کولر",
                full_description="سرویس فصلی کولر گازی شامل شستشو، گاز و تنظیمات.",
                price=380_000,
                duration_minutes=90,
            ),
        ),
    ),
    ProviderSeed(
        email="tech.nova@example.com",
        full_name="پویا نوآور",
        display_name="نوآور IT",
        bio="پشتیبانی فنی، شبکه و بازیابی اطلاعات برای کسب‌وکارها و اشخاص.",
        address="تهران، جردن، خیابان ناهید",
        services=(
            ServiceSeed(
                slug="pc-support",
                title="پشتیبانی کامپیوتر",
                category_slug="technology-it",
                short_description="رفع مشکلات نرم‌افزاری و سخت‌افزاری",
                full_description="عیب‌یابی سیستم، نصب نرم‌افزار و بهینه‌سازی ویندوز.",
                price=180_000,
                duration_minutes=60,
            ),
            ServiceSeed(
                slug="network-setup",
                title="نصب و راه‌اندازی شبکه",
                category_slug="technology-it",
                short_description="پیکربندی مودم، روتر و شبکه اداری",
                full_description="طراحی و پیاده‌سازی شبکه خانگی یا اداری کوچک.",
                price=500_000,
                duration_minutes=120,
            ),
            ServiceSeed(
                slug="data-recovery",
                title="بازیابی اطلاعات",
                category_slug="technology-it",
                short_description="ریکاوری اطلاعات هارد و فلش",
                full_description="بازیابی تخصصی اطلاعات از دست رفته با ابزار حرفه‌ای.",
                price=650_000,
                duration_minutes=90,
            ),
        ),
    ),
)

STATUS_WEIGHTS: list[tuple[BookingStatus, int]] = [
    (BookingStatus.COMPLETED, 36),
    (BookingStatus.CONFIRMED, 20),
    (BookingStatus.PENDING, 12),
    (BookingStatus.CANCELLED, 14),
    (BookingStatus.REJECTED, 10),
    (BookingStatus.NO_SHOW, 8),
]


def _booking_number_for(created_at: datetime) -> str:
    return f"BK-{created_at.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


def _pick_status(rng: random.Random, *, slot_start: datetime) -> BookingStatus:
    now = datetime.now(UTC)
    if slot_start > now:
        return rng.choices(
            [BookingStatus.CONFIRMED, BookingStatus.PENDING, BookingStatus.CANCELLED],
            weights=[55, 30, 15],
            k=1,
        )[0]
    return rng.choices(
        [status for status, _ in STATUS_WEIGHTS],
        weights=[weight for _, weight in STATUS_WEIGHTS],
        k=1,
    )[0]


def _payment_status_for(status: BookingStatus, rng: random.Random) -> PaymentStatus:
    if status == BookingStatus.COMPLETED:
        return PaymentStatus.PAID
    if status == BookingStatus.CONFIRMED:
        return PaymentStatus.PAID if rng.random() < 0.72 else PaymentStatus.UNPAID
    if status == BookingStatus.CANCELLED:
        return PaymentStatus.REFUNDED if rng.random() < 0.35 else PaymentStatus.UNPAID
    return PaymentStatus.UNPAID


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
    session.add(profile_factory(user))
    await user_repo.assign_role(user, role_record)
    await session.flush()
    print(f"  [+] Created user: {email} ({role.value})")
    return await user_repo.get_by_email_with_profiles(email)  # type: ignore[return-value]


async def _load_categories(session) -> dict[str, ServiceCategory]:
    rows = (
        await session.execute(
            select(ServiceCategory).where(ServiceCategory.deleted_at.is_(None))
        )
    ).scalars().all()
    if not rows:
        raise RuntimeError("No categories found. Run migrations first.")
    return {category.slug: category for category in rows}


async def _ensure_provider_bundle(
    session,
    provider_seed: ProviderSeed,
    categories: dict[str, ServiceCategory],
) -> tuple[ProviderProfile, list[Service]]:
    user = await _get_or_create_user(
        session,
        email=provider_seed.email,
        full_name=provider_seed.full_name,
        role=UserRole.PROVIDER,
        profile_factory=lambda u, seed=provider_seed: ProviderProfile(
            user_id=u.id,
            display_name=seed.display_name,
            bio=seed.bio,
            address=seed.address,
            timezone="Asia/Tehran",
            social_links={
                "instagram": f"@{seed.display_name.replace(' ', '_')}",
                "website": f"https://{seed.email.split('@')[0]}.example.com",
            },
        ),
    )
    provider = user.provider_profile
    if provider is None:
        raise RuntimeError(f"Provider profile missing for {provider_seed.email}")

    provider.display_name = provider_seed.display_name
    provider.bio = provider_seed.bio
    provider.address = provider_seed.address
    provider.timezone = "Asia/Tehran"
    provider.social_links = {
        "instagram": f"@{provider_seed.display_name.replace(' ', '_')}",
        "website": f"https://{provider_seed.email.split('@')[0]}.example.com",
    }

    services: list[Service] = []
    for service_seed in provider_seed.services:
        stmt = (
            select(Service)
            .where(Service.provider_id == provider.id)
            .where(Service.slug == service_seed.slug)
            .where(Service.deleted_at.is_(None))
        )
        existing = (await session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            print(f"  [ok] Service exists: {existing.slug}")
            services.append(existing)
            continue

        category = categories.get(service_seed.category_slug)
        if category is None:
            raise RuntimeError(f"Category not found: {service_seed.category_slug}")

        service = Service(
            provider_id=provider.id,
            category_id=category.id,
            title=service_seed.title,
            slug=service_seed.slug,
            short_description=service_seed.short_description,
            full_description=service_seed.full_description,
            price=Decimal(service_seed.price),
            duration_minutes=service_seed.duration_minutes,
            currency="IRR",
            is_active=True,
        )
        session.add(service)
        await session.flush()
        print(f"  [+] Created service: {service.slug}")
        services.append(service)

    await _ensure_schedule(session, provider)
    return provider, services


async def _ensure_schedule(session, provider: ProviderProfile) -> None:
    stmt = select(WorkingDay).where(WorkingDay.provider_id == provider.id)
    existing = list((await session.execute(stmt)).scalars().all())
    if existing:
        return

    for weekday in (
        Weekday.SATURDAY,
        Weekday.SUNDAY,
        Weekday.MONDAY,
        Weekday.TUESDAY,
        Weekday.WEDNESDAY,
        Weekday.THURSDAY,
    ):
        day = WorkingDay(provider_id=provider.id, weekday=int(weekday), is_active=True)
        session.add(day)
        await session.flush()
        session.add(
            WorkingPeriod(
                working_day_id=day.id,
                start_time=time(9, 0),
                end_time=time(18, 0),
                break_start=time(13, 0),
                break_end=time(14, 0),
            )
        )
    await session.flush()
    print(f"  [+] Created schedule for provider {provider.id}")


async def _ensure_customers(session) -> list[CustomerProfile]:
    customers: list[CustomerProfile] = []
    for email, display_name in CUSTOMER_ACCOUNTS:
        user = await _get_or_create_user(
            session,
            email=email,
            full_name=display_name,
            role=UserRole.CUSTOMER,
            profile_factory=lambda u, name=display_name: CustomerProfile(
                user_id=u.id,
                display_name=name,
                preferred_timezone="Asia/Tehran",
            ),
        )
        if user.customer_profile is None:
            raise RuntimeError(f"Customer profile missing for {email}")
        customers.append(user.customer_profile)
    return customers


async def _count_seed_bookings(session) -> int:
    stmt = select(func.count()).select_from(Booking).where(Booking.notes.contains(SEED_MARKER))
    return int((await session.execute(stmt)).scalar_one())


async def _slot_is_free(session, provider_id, start: datetime, end: datetime) -> bool:
    stmt = (
        select(TimeSlot.id)
        .where(TimeSlot.provider_id == provider_id)
        .where(TimeSlot.start_datetime < end)
        .where(TimeSlot.end_datetime > start)
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none() is None


async def _generate_available_slots(
    session,
    provider: ProviderProfile,
    services: list[Service],
    *,
    start: date,
    end: date,
) -> None:
    if not services:
        return

    # One service per provider avoids provider-level slot overlap constraint.
    service = services[0]
    now = datetime.now(UTC)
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
    created = 0

    count_stmt = (
        select(func.count())
        .select_from(TimeSlot)
        .where(TimeSlot.service_id == service.id)
        .where(TimeSlot.start_datetime >= datetime.combine(start, time.min, tzinfo=UTC))
        .where(TimeSlot.status == SlotStatus.AVAILABLE.value)
    )
    existing_count = int((await session.execute(count_stmt)).scalar_one())
    if existing_count >= 12:
        return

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
                    if not await _slot_is_free(session, provider.id, start_dt, end_dt):
                        continue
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
                    created += 1
        current += timedelta(days=1)

    if created:
        await session.flush()
        print(f"  [+] Generated {created} available slots for provider {provider.id}")


async def _create_historical_bookings(
    session,
    *,
    providers: list[tuple[ProviderProfile, list[Service]]],
    customers: list[CustomerProfile],
    rng: random.Random,
) -> None:
    today = datetime.now(TEHRAN).date()
    start_day = today - timedelta(days=HISTORY_DAYS)
    end_day = today + timedelta(days=FUTURE_DAYS)
    created = 0

    day = start_day
    while day <= end_day:
        daily_count = rng.randint(2, 5) if day.weekday() != 4 else rng.randint(1, 3)
        for _ in range(daily_count):
            placed = False
            for _attempt in range(24):
                provider, services = rng.choice(providers)
                service = rng.choice(services)
                customer = rng.choice(customers)
                hour = rng.choice([9, 10, 11, 12, 14, 15, 16, 17])
                slot_start_local = datetime.combine(day, time(hour, 0), tzinfo=TEHRAN)
                slot_end_local = slot_start_local + timedelta(minutes=service.duration_minutes)
                slot_start = slot_start_local.astimezone(UTC)
                slot_end = slot_end_local.astimezone(UTC)

                if not await _slot_is_free(session, provider.id, slot_start, slot_end):
                    continue

                status = _pick_status(rng, slot_start=slot_start)
                payment_status = _payment_status_for(status, rng)
                created_at_local = slot_start_local - timedelta(
                    days=rng.randint(1, 4), hours=rng.randint(1, 8)
                )
                created_at = created_at_local.astimezone(UTC)

                slot = TimeSlot(
                    provider_id=provider.id,
                    service_id=service.id,
                    start_datetime=slot_start,
                    end_datetime=slot_end,
                    duration_minutes=service.duration_minutes,
                    status=SlotStatus.BOOKED.value,
                    is_active=True,
                )
                session.add(slot)
                await session.flush()

                booking = Booking(
                    booking_number=_booking_number_for(created_at),
                    customer_id=customer.id,
                    provider_id=provider.id,
                    service_id=service.id,
                    slot_id=slot.id,
                    booking_status=status.value,
                    payment_status=payment_status.value,
                    booking_price=service.price,
                    notes=f"رزرو نمونه داشبورد {SEED_MARKER}",
                )
                booking.created_at = created_at
                booking.updated_at = created_at
                if status == BookingStatus.CANCELLED:
                    booking.cancelled_at = min(slot_start, datetime.now(UTC))
                    booking.cancellation_reason = "لغو توسط مشتری"
                session.add(booking)
                await session.flush()

                if payment_status == PaymentStatus.PAID:
                    paid_at = created_at + timedelta(hours=rng.randint(1, 24))
                    payment = Payment(
                        booking_id=booking.id,
                        customer_id=customer.id,
                        amount=service.price,
                        currency="IRR",
                        payment_method=rng.choice(
                            [
                                PaymentMethod.ONLINE.value,
                                PaymentMethod.CARD.value,
                                PaymentMethod.CASH.value,
                            ]
                        ),
                        transaction_ref=f"TX-{secrets.token_hex(4).upper()}",
                        status=PaymentRecordStatus.COMPLETED.value,
                        paid_at=paid_at,
                        notes=SEED_MARKER,
                    )
                    payment.created_at = paid_at
                    payment.updated_at = paid_at
                    session.add(payment)

                if status == BookingStatus.COMPLETED and rng.random() < 0.62:
                    review = Review(
                        booking_id=booking.id,
                        customer_id=customer.id,
                        service_id=service.id,
                        provider_id=provider.id,
                        rating=rng.choices([3, 4, 4, 5, 5, 5], k=1)[0],
                        comment=rng.choice(REVIEW_COMMENTS),
                        is_visible=True,
                    )
                    review.created_at = slot_end + timedelta(hours=rng.randint(1, 12))
                    review.updated_at = review.created_at
                    session.add(review)

                created += 1
                placed = True
                break

            if created >= ENRICHED_BOOKING_TARGET:
                await session.flush()
                print(f"  [+] Created {created} historical bookings")
                return

        day += timedelta(days=1)

    await session.flush()
    print(f"  [+] Created {created} historical bookings")


async def _refresh_service_aggregates(session, services: list[Service]) -> None:
    for service in services:
        booking_count = int(
            (
                await session.execute(
                    select(func.count())
                    .select_from(Booking)
                    .where(Booking.service_id == service.id)
                    .where(
                        Booking.booking_status.in_(
                            [
                                BookingStatus.CONFIRMED.value,
                                BookingStatus.COMPLETED.value,
                                BookingStatus.NO_SHOW.value,
                            ]
                        )
                    )
                )
            ).scalar_one()
        )
        service.total_bookings = booking_count

        review_rows = (
            await session.execute(
                select(func.avg(Review.rating), func.count())
                .where(Review.service_id == service.id)
                .where(Review.is_visible.is_(True))
                .where(Review.deleted_at.is_(None))
            )
        ).one()
        avg_rating, total_reviews = review_rows
        service.total_reviews = int(total_reviews or 0)
        service.average_rating = Decimal(str(avg_rating or 0)).quantize(Decimal("0.01"))

    await session.flush()
    print("  [+] Refreshed service booking/review aggregates")


async def seed() -> None:
    print("Seeding demo data...")
    rng = random.Random(42)

    async with AsyncSessionLocal() as session:
        try:
            await _get_or_create_user(
                session,
                email=DEMO_USERS["admin"],
                full_name="مدیر سیستم",
                role=UserRole.ADMIN,
                profile_factory=lambda u: CustomerProfile(user_id=u.id, display_name="مدیر سیستم"),
            )

            categories = await _load_categories(session)
            customers = await _ensure_customers(session)

            provider_bundles: list[tuple[ProviderProfile, list[Service]]] = []
            all_services: list[Service] = []
            for provider_seed in PROVIDER_ACCOUNTS:
                print(f"\nProvider: {provider_seed.email}")
                provider, services = await _ensure_provider_bundle(session, provider_seed, categories)
                provider_bundles.append((provider, services))
                all_services.extend(services)

            today = datetime.now(TEHRAN).date()
            for provider, services in provider_bundles:
                await _generate_available_slots(
                    session,
                    provider,
                    services,
                    start=today,
                    end=today + timedelta(days=FUTURE_DAYS),
                )

            existing_seed_bookings = await _count_seed_bookings(session)
            if existing_seed_bookings >= ENRICHED_BOOKING_TARGET:
                print(f"\n  [ok] Rich seed data already present ({existing_seed_bookings} bookings)")
            else:
                print("\nGenerating one month of booking history...")
                await _create_historical_bookings(
                    session,
                    providers=provider_bundles,
                    customers=customers,
                    rng=rng,
                )

            await _refresh_service_aggregates(session, all_services)
            await session.commit()

            print("\nDemo seed complete!")
            print("\nLogin credentials (password for all): Demo1234!")
            print("  admin     -> admin@example.com")
            print("  provider  -> provider@example.com")
            print("  provider  -> beauty.parsian@example.com")
            print("  provider  -> academy.skill@example.com")
            print("  provider  -> home.arya@example.com")
            print("  provider  -> tech.nova@example.com")
            print("  customer  -> customer@example.com (+ 8 more customers)")
        except Exception:
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed())
