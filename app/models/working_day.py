import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import Weekday
from app.models.base import BaseModel


class WorkingDay(BaseModel):
    __tablename__ = "working_days"
    __table_args__ = (
        UniqueConstraint("provider_id", "weekday", name="uq_working_days_provider_weekday"),
    )

    provider_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("provider_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    provider: Mapped["ProviderProfile"] = relationship(back_populates="working_days")  # noqa: F821
    periods: Mapped[list["WorkingPeriod"]] = relationship(  # noqa: F821
        back_populates="working_day",
        cascade="all, delete-orphan",
        order_by="WorkingPeriod.start_time",
    )

    @property
    def weekday_label(self) -> str:
        return Weekday(self.weekday).name.title()
