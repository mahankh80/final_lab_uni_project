from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field

from app.core.enums import PaymentMethod, PaymentRecordStatus
from app.schemas.common import BaseSchema


class CreatePaymentRequest(BaseSchema):
    booking_id: UUID
    payment_method: PaymentMethod = PaymentMethod.ONLINE
    notes: str | None = Field(default=None, max_length=500)


class PaymentResponse(BaseSchema):
    id: UUID
    booking_id: UUID
    booking_number: str
    customer_id: UUID
    amount: Decimal
    currency: str
    payment_method: PaymentMethod
    transaction_ref: str | None
    status: PaymentRecordStatus
    paid_at: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class PaymentReceiptResponse(PaymentResponse):
    service_title: str
    customer_name: str
    provider_name: str
    slot_start: datetime
    slot_end: datetime


class PaymentListQuery(BaseSchema):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
    status: PaymentRecordStatus | None = None
