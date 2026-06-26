from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import SlotStatus, UserRole
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.provider_profile import ProviderProfile
from app.models.service import Service
from app.models.time_slot import TimeSlot
from app.models.user import User
from app.models.working_day import WorkingDay
from app.models.working_period import WorkingPeriod
from app.repositories.service_repository import ServiceRepository
from app.repositories.time_slot_repository import SlotCalendarFilters, TimeSlotRepository
from app.repositories.working_day_repository import WorkingDayRepository
from app.schemas.common import PaginatedResponse
from app.schemas.scheduling import (
    CalendarQuery,
    CalendarResponse,
    CreateScheduleRequest,
    GenerateSlotsRequest,
    GenerateSlotsResponse,
    ScheduleListResponse,
    TimeSlotResponse,
    UpdateScheduleRequest,
    WorkingDayResponse,
    WorkingPeriodResponse,
)
from app.utils.slot_generator import (
    generate_period_slots,
    validate_break_range,
    validate_non_overlapping_periods,
    validate_time_range,
)
from app.utils.timezone_utils import local_date_weekday


class SchedulingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.working_day_repo = WorkingDayRepository(session)
        self.time_slot_repo = TimeSlotRepository(session)
        self.service_repo = ServiceRepository(session)

    async def create_schedule(
        self,
        user: User,
        data: CreateScheduleRequest,
    ) -> WorkingDayResponse:
        provider = self._require_provider(user)
        self._ensure_provider_owner(user, provider)

        existing = await self.working_day_repo.get_by_provider_and_weekday(
            provider.id,
            int(data.weekday),
        )
        if existing is not None:
            raise ConflictException(
                message="A working schedule already exists for this weekday.",
                details={"weekday": data.weekday.name, "field": "weekday"},
            )

        self._validate_period_inputs(data.periods)

        working_day = WorkingDay(
            provider_id=provider.id,
            weekday=int(data.weekday),
            is_active=data.is_active,
        )
        await self.working_day_repo.add(working_day)
        await self._replace_periods(working_day, data.periods)

        loaded = await self.working_day_repo.get_by_id_with_periods(working_day.id)
        if loaded is None:
            raise BadRequestException(message="Failed to create working schedule.")
        return self._build_working_day_response(loaded)

    async def update_schedule(
        self,
        user: User,
        schedule_id: UUID,
        data: UpdateScheduleRequest,
    ) -> WorkingDayResponse:
        working_day = await self._get_working_day_or_404(schedule_id)
        self._ensure_can_manage_schedule(user, working_day)

        if data.is_active is not None:
            working_day.is_active = data.is_active

        if data.periods is not None:
            self._validate_period_inputs(data.periods)
            await self._replace_periods(working_day, data.periods)

        await self.session.flush()
        loaded = await self.working_day_repo.get_by_id_with_periods(working_day.id)
        if loaded is None:
            raise NotFoundException(message="Working schedule not found.")
        return self._build_working_day_response(loaded)

    async def delete_schedule(self, user: User, schedule_id: UUID) -> None:
        working_day = await self._get_working_day_or_404(schedule_id)
        self._ensure_can_manage_schedule(user, working_day)
        await self.working_day_repo.delete(working_day)

    async def deactivate_schedule(self, user: User, schedule_id: UUID) -> WorkingDayResponse:
        return await self.update_schedule(
            user,
            schedule_id,
            UpdateScheduleRequest(is_active=False),
        )

    async def list_provider_schedule(
        self,
        user: User | None,
        provider_id: UUID,
    ) -> ScheduleListResponse:
        provider = await self._get_provider_or_404(provider_id)
        is_admin = self._is_admin(user)
        is_owner = self._is_provider_owner(user, provider)

        if not is_admin and not is_owner:
            raise ForbiddenException(message="You do not have permission to view this schedule.")

        working_days = await self.working_day_repo.list_by_provider(provider.id)
        return ScheduleListResponse(
            provider_id=provider.id,
            timezone=provider.timezone,
            working_days=[self._build_working_day_response(day) for day in working_days],
        )

    async def generate_slots(
        self,
        user: User,
        data: GenerateSlotsRequest,
    ) -> GenerateSlotsResponse:
        provider = self._require_provider(user)
        service = await self._get_owned_service_or_404(provider.id, data.service_id)

        if not service.is_bookable:
            raise BadRequestException(message="Cannot generate slots for an inactive service.")

        if data.start_date < datetime.now(ZoneInfo(provider.timezone)).date():
            raise BadRequestException(message="Cannot generate slots for dates in the past.")

        await self._expire_stale_slots()

        working_days = await self.working_day_repo.list_active_by_provider(provider.id)
        if not working_days:
            raise BadRequestException(message="No active working schedule configured.")

        working_day_map = {day.weekday: day for day in working_days}
        now = datetime.now(UTC)
        generated: list[TimeSlot] = []
        skipped = 0

        current_date = data.start_date
        while current_date <= data.end_date:
            weekday = local_date_weekday(current_date)
            working_day = working_day_map.get(weekday)
            if working_day is not None:
                for period in working_day.periods:
                    candidate_slots = generate_period_slots(
                        slot_date=current_date,
                        period_start=period.start_time,
                        period_end=period.end_time,
                        break_start=period.break_start,
                        break_end=period.break_end,
                        duration_minutes=service.duration_minutes,
                        timezone=provider.timezone,
                        now=now,
                    )
                    for start_dt, end_dt in candidate_slots:
                        overlap = await self.time_slot_repo.find_overlapping(
                            provider_id=provider.id,
                            start_datetime=start_dt,
                            end_datetime=end_dt,
                        )
                        if overlap is not None:
                            skipped += 1
                            continue

                        generated.append(
                            TimeSlot(
                                provider_id=provider.id,
                                service_id=service.id,
                                start_datetime=start_dt,
                                end_datetime=end_dt,
                                duration_minutes=service.duration_minutes,
                                status=SlotStatus.AVAILABLE.value,
                                is_active=True,
                            )
                        )
            current_date += timedelta(days=1)

        created_count = await self.time_slot_repo.bulk_create(generated)
        return GenerateSlotsResponse(
            service_id=service.id,
            generated_count=created_count,
            skipped_count=skipped,
            start_date=data.start_date,
            end_date=data.end_date,
        )

    async def get_provider_calendar(
        self,
        user: User | None,
        provider_id: UUID,
        query: CalendarQuery,
    ) -> CalendarResponse:
        provider = await self._get_provider_or_404(provider_id)
        self._ensure_can_view_calendar(user, provider)

        await self._expire_stale_slots()

        start_dt, end_dt = self._date_range_to_datetimes(
            query.start_date,
            query.end_date,
            provider.timezone,
        )
        offset = (query.page - 1) * query.size
        filters = SlotCalendarFilters(
            provider_id=provider.id,
            service_id=query.service_id,
            start_datetime=start_dt,
            end_datetime=end_dt,
            status=query.status,
            only_active=not self._is_admin(user),
        )
        slots, total = await self.time_slot_repo.list_calendar(
            filters,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0

        return CalendarResponse(
            provider_id=provider.id,
            provider_name=provider.display_name,
            timezone=provider.timezone,
            slots=[self._build_slot_response(slot) for slot in slots],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def get_my_calendar(self, user: User, query: CalendarQuery) -> CalendarResponse:
        provider = self._require_provider(user)
        return await self.get_provider_calendar(user, provider.id, query)

    async def get_service_available_slots(
        self,
        service_id: UUID,
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        next_only: bool = False,
        page: int = 1,
        size: int = 50,
    ) -> PaginatedResponse[TimeSlotResponse] | TimeSlotResponse | None:
        service = await self.service_repo.get_by_id_with_relations(service_id)
        if service is None or service.is_deleted or not service.is_active:
            raise NotFoundException(message="Service not found.")

        provider = service.provider
        await self._expire_stale_slots()
        now = datetime.now(UTC)

        if next_only:
            slot = await self.time_slot_repo.get_next_available(
                service_id=service.id,
                provider_id=provider.id,
                after=now,
            )
            if slot is None or not slot.is_bookable or slot.end_datetime <= now:
                return None
            return self._build_slot_response(slot)

        tz = ZoneInfo(provider.timezone)
        today = datetime.now(tz).date()
        range_start = start_date or today
        range_end = end_date or (range_start + timedelta(days=30))

        if range_start < today:
            range_start = today

        start_dt, end_dt = self._date_range_to_datetimes(range_start, range_end, provider.timezone)
        offset = (page - 1) * size
        filters = SlotCalendarFilters(
            provider_id=provider.id,
            service_id=service.id,
            start_datetime=max(start_dt, now),
            end_datetime=end_dt,
            only_bookable=True,
        )
        slots, total = await self.time_slot_repo.list_calendar(filters, offset=offset, limit=size)
        bookable = [slot for slot in slots if slot.end_datetime > now and slot.is_bookable]
        pages = (total + size - 1) // size if total else 0

        return PaginatedResponse(
            items=[self._build_slot_response(slot) for slot in bookable],
            total=total,
            page=page,
            size=size,
            pages=pages,
        )

    async def activate_slot(self, user: User, slot_id: UUID) -> TimeSlotResponse:
        slot = await self._get_slot_or_404(slot_id)
        self._ensure_can_manage_slot(user, slot)

        if slot.status == SlotStatus.BOOKED.value:
            raise BadRequestException(message="Cannot activate a booked slot.")

        if slot.end_datetime <= datetime.now(UTC):
            raise BadRequestException(message="Cannot activate an expired slot.")

        overlap = await self.time_slot_repo.find_overlapping(
            provider_id=slot.provider_id,
            start_datetime=slot.start_datetime,
            end_datetime=slot.end_datetime,
            exclude_slot_id=slot.id,
        )
        if overlap is not None:
            raise ConflictException(message="Activating this slot would create a schedule conflict.")

        slot.is_active = True
        if slot.status == SlotStatus.BLOCKED.value:
            slot.status = SlotStatus.AVAILABLE.value
        await self.session.flush()
        return self._build_slot_response(slot)

    async def deactivate_slot(self, user: User, slot_id: UUID) -> TimeSlotResponse:
        slot = await self._get_slot_or_404(slot_id)
        self._ensure_can_manage_slot(user, slot)

        if slot.status == SlotStatus.BOOKED.value:
            raise BadRequestException(message="Cannot deactivate a booked slot.")

        slot.is_active = False
        slot.status = SlotStatus.BLOCKED.value
        await self.session.flush()
        return self._build_slot_response(slot)

    async def release_slot_for_cancelled_booking(self, slot_id: UUID) -> None:
        """Called by the booking module when a booking is cancelled."""
        slot = await self.time_slot_repo.get_by_id(slot_id)
        if slot is None:
            raise NotFoundException(message="Time slot not found.")

        if slot.end_datetime <= datetime.now(UTC):
            slot.mark_expired()
        else:
            slot.mark_available()
            slot.is_active = True
        await self.session.flush()

    async def reserve_slot_for_booking(self, slot_id: UUID) -> TimeSlot:
        """Called by the booking module to lock a slot for booking."""
        slot = await self.time_slot_repo.get_by_id(slot_id)
        if slot is None:
            raise NotFoundException(message="Time slot not found.")

        await self._expire_stale_slots()

        if not slot.is_bookable or slot.end_datetime <= datetime.now(UTC):
            raise BadRequestException(message="This slot is not available for booking.")

        slot.mark_booked()
        await self.session.flush()
        return slot

    async def _expire_stale_slots(self) -> None:
        now = datetime.now(UTC)
        await self.time_slot_repo.expire_past_available(now=now)
        await self.time_slot_repo.expire_past_blocked(now=now)

    async def _get_working_day_or_404(self, schedule_id: UUID) -> WorkingDay:
        working_day = await self.working_day_repo.get_by_id_with_periods(schedule_id)
        if working_day is None:
            raise NotFoundException(message="Working schedule not found.")
        return working_day

    async def _get_slot_or_404(self, slot_id: UUID) -> TimeSlot:
        slot = await self.time_slot_repo.get_by_id_with_relations(slot_id)
        if slot is None:
            raise NotFoundException(message="Time slot not found.")
        return slot

    async def _get_owned_service_or_404(self, provider_id: UUID, service_id: UUID) -> Service:
        service = await self.service_repo.get_by_id_with_relations(service_id)
        if service is None or service.is_deleted:
            raise NotFoundException(message="Service not found.")
        if service.provider_id != provider_id:
            raise ForbiddenException(message="Service does not belong to this provider.")
        return service

    async def _get_provider_or_404(self, provider_id: UUID) -> ProviderProfile:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        stmt = (
            select(ProviderProfile)
            .where(ProviderProfile.id == provider_id)
            .where(ProviderProfile.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        provider = result.scalar_one_or_none()
        if provider is None:
            raise NotFoundException(message="Provider not found.")
        return provider

    async def _replace_periods(self, working_day: WorkingDay, periods) -> None:
        working_day.periods.clear()
        await self.session.flush()

        for period_input in periods:
            working_day.periods.append(
                WorkingPeriod(
                    working_day_id=working_day.id,
                    start_time=period_input.start_time,
                    end_time=period_input.end_time,
                    break_start=period_input.break_start,
                    break_end=period_input.break_end,
                )
            )
        await self.session.flush()

    @staticmethod
    def _validate_period_inputs(periods) -> None:
        ranges: list[tuple] = []
        for period in periods:
            validate_time_range(period.start_time, period.end_time)
            validate_break_range(
                period.start_time,
                period.end_time,
                period.break_start,
                period.break_end,
            )
            ranges.append((period.start_time, period.end_time))
        validate_non_overlapping_periods(ranges)

    @staticmethod
    def _date_range_to_datetimes(start: date, end: date, timezone: str) -> tuple[datetime, datetime]:
        tz = ZoneInfo(timezone)
        start_dt = datetime.combine(start, datetime.min.time(), tzinfo=tz)
        end_dt = datetime.combine(end, datetime.max.time().replace(microsecond=0), tzinfo=tz)
        return start_dt, end_dt

    def _ensure_can_manage_schedule(self, user: User, working_day: WorkingDay) -> None:
        if self._is_admin(user):
            return
        provider = self._require_provider(user)
        if working_day.provider_id != provider.id:
            raise ForbiddenException(message="You do not have permission to manage this schedule.")

    def _ensure_can_manage_slot(self, user: User, slot: TimeSlot) -> None:
        if self._is_admin(user):
            return
        provider = self._require_provider(user)
        if slot.provider_id != provider.id:
            raise ForbiddenException(message="You do not have permission to manage this slot.")

    def _ensure_can_view_calendar(self, user: User | None, provider: ProviderProfile) -> None:
        if user is None:
            return
        if self._is_admin(user) or self._is_provider_owner(user, provider):
            return
        if UserRole.CUSTOMER.value in user.role_names:
            return
        raise ForbiddenException(message="You do not have permission to view this calendar.")

    @staticmethod
    def _is_admin(user: User | None) -> bool:
        return user is not None and UserRole.ADMIN.value in user.role_names

    @staticmethod
    def _require_provider(user: User) -> ProviderProfile:
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Only service providers can perform this action.")
        if user.provider_profile is None:
            raise BadRequestException(message="Provider profile is not configured.")
        return user.provider_profile

    @staticmethod
    def _is_provider_owner(user: User | None, provider: ProviderProfile) -> bool:
        return (
            user is not None
            and user.provider_profile is not None
            and user.provider_profile.id == provider.id
        )

    @staticmethod
    def _ensure_provider_owner(user: User, provider: ProviderProfile) -> None:
        if user.provider_profile is None or user.provider_profile.id != provider.id:
            raise ForbiddenException(message="You can only manage your own schedule.")

    @staticmethod
    def _build_working_day_response(working_day: WorkingDay) -> WorkingDayResponse:
        return WorkingDayResponse(
            id=working_day.id,
            provider_id=working_day.provider_id,
            weekday=working_day.weekday,
            weekday_label=working_day.weekday_label,
            is_active=working_day.is_active,
            periods=[
                WorkingPeriodResponse.model_validate(period)
                for period in working_day.periods
            ],
            created_at=working_day.created_at,
            updated_at=working_day.updated_at,
        )

    @staticmethod
    def _build_slot_response(slot: TimeSlot) -> TimeSlotResponse:
        return TimeSlotResponse(
            id=slot.id,
            provider_id=slot.provider_id,
            service_id=slot.service_id,
            service_title=slot.service.title,
            start_datetime=slot.start_datetime,
            end_datetime=slot.end_datetime,
            duration_minutes=slot.duration_minutes,
            status=SlotStatus(slot.status),
            is_active=slot.is_active,
            is_bookable=slot.is_bookable and slot.end_datetime > datetime.now(UTC),
            created_at=slot.created_at,
        )
