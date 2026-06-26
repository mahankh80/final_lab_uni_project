"""007_booking_slot_partial_unique

Allow rebooking slots after cancellation/rejection via partial unique index.

Revision ID: 007_booking_slot_partial_unique
Revises: 006_provider_social_links
Create Date: 2026-06-14

"""

from typing import Sequence, Union

from alembic import op

revision: str = "007_booking_slot_partial_unique"
down_revision: Union[str, None] = "006_provider_social_links"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("bookings_slot_id_key", "bookings", type_="unique")
    op.create_index(
        "uq_bookings_slot_id_active",
        "bookings",
        ["slot_id"],
        unique=True,
        postgresql_where="booking_status NOT IN ('cancelled', 'rejected')",
    )


def downgrade() -> None:
    op.drop_index("uq_bookings_slot_id_active", table_name="bookings")
    op.create_unique_constraint("bookings_slot_id_key", "bookings", ["slot_id"])
