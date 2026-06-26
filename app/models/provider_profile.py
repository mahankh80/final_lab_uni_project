import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel
from app.models.mixins.soft_delete import SoftDeleteMixin


class ProviderProfile(BaseModel, SoftDeleteMixin):
    __tablename__ = "provider_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    profile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    social_links: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship(back_populates="provider_profile")  # noqa: F821
    services: Mapped[list["Service"]] = relationship(  # noqa: F821
        back_populates="provider",
    )
    working_days: Mapped[list["WorkingDay"]] = relationship(  # noqa: F821
        back_populates="provider",
        cascade="all, delete-orphan",
    )
    time_slots: Mapped[list["TimeSlot"]] = relationship(  # noqa: F821
        back_populates="provider",
    )
    bookings: Mapped[list["Booking"]] = relationship(back_populates="provider")  # noqa: F821
    reviews: Mapped[list["Review"]] = relationship(back_populates="provider")  # noqa: F821
