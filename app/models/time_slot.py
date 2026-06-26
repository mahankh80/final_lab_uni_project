import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import SlotStatus


class TimeSlot(Base):
    __tablename__ = "time_slots"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("provider_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=SlotStatus.AVAILABLE.value,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    provider: Mapped["ProviderProfile"] = relationship(back_populates="time_slots")  # noqa: F821
    service: Mapped["Service"] = relationship(back_populates="time_slots")  # noqa: F821
    booking: Mapped["Booking | None"] = relationship(  # noqa: F821
        back_populates="slot",
        uselist=False,
    )

    @property
    def is_bookable(self) -> bool:
        return (
            self.is_active
            and self.status == SlotStatus.AVAILABLE.value
        )

    def mark_booked(self) -> None:
        self.status = SlotStatus.BOOKED.value

    def mark_available(self) -> None:
        self.status = SlotStatus.AVAILABLE.value

    def mark_blocked(self) -> None:
        self.status = SlotStatus.BLOCKED.value

    def mark_expired(self) -> None:
        self.status = SlotStatus.EXPIRED.value
