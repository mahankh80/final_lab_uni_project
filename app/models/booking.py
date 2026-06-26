import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import BookingStatus, PaymentStatus
from app.models.base import BaseModel


class Booking(BaseModel):
    __tablename__ = "bookings"

    booking_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customer_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("provider_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("services.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    slot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("time_slots.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    booking_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=BookingStatus.PENDING.value,
        index=True,
    )
    payment_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=PaymentStatus.UNPAID.value,
        index=True,
    )
    booking_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    customer: Mapped["CustomerProfile"] = relationship(back_populates="bookings")  # noqa: F821
    provider: Mapped["ProviderProfile"] = relationship(back_populates="bookings")  # noqa: F821
    service: Mapped["Service"] = relationship(back_populates="bookings")  # noqa: F821
    slot: Mapped["TimeSlot"] = relationship(back_populates="booking")  # noqa: F821
    payment_record: Mapped["Payment | None"] = relationship(  # noqa: F821
        back_populates="booking",
        uselist=False,
    )
    review: Mapped["Review | None"] = relationship(  # noqa: F821
        back_populates="booking",
        uselist=False,
    )

    @property
    def status(self) -> BookingStatus:
        return BookingStatus(self.booking_status)

    @property
    def payment(self) -> PaymentStatus:
        return PaymentStatus(self.payment_status)

    def transition_to(self, target: BookingStatus) -> None:
        from app.core.booking_state import validate_transition

        validate_transition(self.status, target)
        self.booking_status = target.value
