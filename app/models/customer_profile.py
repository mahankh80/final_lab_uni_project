import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel
from app.models.mixins.soft_delete import SoftDeleteMixin


class CustomerProfile(BaseModel, SoftDeleteMixin):
    __tablename__ = "customer_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    profile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")

    user: Mapped["User"] = relationship(back_populates="customer_profile")  # noqa: F821
    bookings: Mapped[list["Booking"]] = relationship(back_populates="customer")  # noqa: F821
    payments: Mapped[list["Payment"]] = relationship(back_populates="customer")  # noqa: F821
    reviews: Mapped[list["Review"]] = relationship(back_populates="customer")  # noqa: F821
