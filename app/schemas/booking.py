from datetime import date, datetime
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.core.enums import BookingSortOption, BookingStatus, PaymentStatus
from app.schemas.common import BaseSchema


class CreateBookingRequest(BaseSchema):
    slot_id: UUID
    notes: str | None = Field(default=None, max_length=2000)


class CancelBookingRequest(BaseSchema):
    reason: str = Field(min_length=3, max_length=1000)


class RejectBookingRequest(BaseSchema):
    reason: str = Field(min_length=3, max_length=1000)


class SlotSummary(BaseSchema):
    id: UUID
    start_datetime: datetime
    end_datetime: datetime
    duration_minutes: int


class ServiceSummary(BaseSchema):
    id: UUID
    title: str
    duration_minutes: int


class ProviderSummary(BaseSchema):
    id: UUID
    display_name: str


class CustomerSummary(BaseSchema):
    id: UUID
    display_name: str


class BookingResponse(BaseSchema):
    id: UUID
    booking_number: str
    customer_id: UUID
    provider_id: UUID
    service_id: UUID
    slot_id: UUID
    booking_status: BookingStatus
    payment_status: PaymentStatus
    booking_price: float
    notes: str | None = None
    cancelled_at: datetime | None = None
    cancellation_reason: str | None = None
    customer: CustomerSummary
    provider: ProviderSummary
    service: ServiceSummary
    slot: SlotSummary
    created_at: datetime
    updated_at: datetime


class BookingListQuery(BaseSchema):
    booking_status: BookingStatus | None = None
    payment_status: PaymentStatus | None = None
    provider_id: UUID | None = None
    customer_id: UUID | None = None
    service_id: UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    sort_by: BookingSortOption = BookingSortOption.NEWEST
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)

    @model_validator(mode="after")
    def validate_dates(self) -> "BookingListQuery":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self
