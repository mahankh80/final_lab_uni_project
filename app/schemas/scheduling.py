from datetime import date, datetime, time
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.core.enums import SlotStatus, Weekday
from app.schemas.common import BaseSchema

MAX_SLOT_GENERATION_DAYS = 90


class WorkingPeriodInput(BaseSchema):
    start_time: time
    end_time: time
    break_start: time | None = None
    break_end: time | None = None

    @model_validator(mode="after")
    def validate_period(self) -> "WorkingPeriodInput":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time.")
        if (self.break_start is None) ^ (self.break_end is None):
            raise ValueError("break_start and break_end must both be provided or both omitted.")
        if self.break_start and self.break_end:
            if self.break_end <= self.break_start:
                raise ValueError("break_end must be after break_start.")
            if self.break_start < self.start_time or self.break_end > self.end_time:
                raise ValueError("Break period must fall within working hours.")
        return self


class WorkingPeriodResponse(BaseSchema):
    id: UUID
    start_time: time
    end_time: time
    break_start: time | None = None
    break_end: time | None = None


class WorkingDayResponse(BaseSchema):
    id: UUID
    provider_id: UUID
    weekday: int
    weekday_label: str
    is_active: bool
    periods: list[WorkingPeriodResponse]
    created_at: datetime
    updated_at: datetime


class CreateScheduleRequest(BaseSchema):
    weekday: Weekday
    is_active: bool = True
    periods: list[WorkingPeriodInput] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_periods(self) -> "CreateScheduleRequest":
        ranges = [(period.start_time, period.end_time) for period in self.periods]
        sorted_ranges = sorted(ranges, key=lambda item: item[0])
        for index in range(1, len(sorted_ranges)):
            if sorted_ranges[index][0] < sorted_ranges[index - 1][1]:
                raise ValueError("Working periods cannot overlap on the same day.")
        return self


class UpdateScheduleRequest(BaseSchema):
    is_active: bool | None = None
    periods: list[WorkingPeriodInput] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def validate_periods(self) -> "UpdateScheduleRequest":
        if self.periods is None:
            return self
        ranges = [(period.start_time, period.end_time) for period in self.periods]
        sorted_ranges = sorted(ranges, key=lambda item: item[0])
        for index in range(1, len(sorted_ranges)):
            if sorted_ranges[index][0] < sorted_ranges[index - 1][1]:
                raise ValueError("Working periods cannot overlap on the same day.")
        return self


class GenerateSlotsRequest(BaseSchema):
    service_id: UUID
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self) -> "GenerateSlotsRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        if (self.end_date - self.start_date).days > MAX_SLOT_GENERATION_DAYS:
            raise ValueError(f"Date range cannot exceed {MAX_SLOT_GENERATION_DAYS} days.")
        return self


class GenerateSlotsResponse(BaseSchema):
    service_id: UUID
    generated_count: int
    skipped_count: int
    start_date: date
    end_date: date


class CalendarQuery(BaseSchema):
    start_date: date
    end_date: date
    service_id: UUID | None = None
    status: SlotStatus | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=100, ge=1, le=500)

    @model_validator(mode="after")
    def validate_range(self) -> "CalendarQuery":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class AvailableSlotsQuery(BaseSchema):
    start_date: date | None = None
    end_date: date | None = None
    next_only: bool = False
    page: int = Field(default=1, ge=1)
    size: int = Field(default=50, ge=1, le=200)

    @model_validator(mode="after")
    def validate_range(self) -> "AvailableSlotsQuery":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class TimeSlotResponse(BaseSchema):
    id: UUID
    provider_id: UUID
    service_id: UUID
    service_title: str
    start_datetime: datetime
    end_datetime: datetime
    duration_minutes: int
    status: SlotStatus
    is_active: bool
    is_bookable: bool
    created_at: datetime


class CalendarResponse(BaseSchema):
    provider_id: UUID
    provider_name: str
    timezone: str
    slots: list[TimeSlotResponse]
    total: int
    page: int
    size: int
    pages: int


class ScheduleListResponse(BaseSchema):
    provider_id: UUID
    timezone: str
    working_days: list[WorkingDayResponse]
