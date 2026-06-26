"""003_scheduling_engine

Revision ID: 003_scheduling_engine
Revises: 002_service_catalog
Create Date: 2026-06-14

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003_scheduling_engine"
down_revision: Union[str, None] = "002_service_catalog"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.create_table(
        "working_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["provider_id"], ["provider_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id", "weekday", name="uq_working_days_provider_weekday"),
    )
    op.create_index("ix_working_days_provider_id", "working_days", ["provider_id"])
    op.create_index(
        "ix_working_days_active",
        "working_days",
        ["provider_id", "weekday"],
        postgresql_where=sa.text("is_active = true"),
    )

    op.create_table(
        "working_periods",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("working_day_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("break_start", sa.Time(), nullable=True),
        sa.Column("break_end", sa.Time(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("end_time > start_time", name="ck_working_periods_valid_range"),
        sa.CheckConstraint(
            "(break_start IS NULL AND break_end IS NULL) OR (break_start IS NOT NULL AND break_end IS NOT NULL)",
            name="ck_working_periods_break_pair",
        ),
        sa.CheckConstraint(
            "break_start IS NULL OR (break_start >= start_time AND break_end <= end_time)",
            name="ck_working_periods_break_bounds",
        ),
        sa.ForeignKeyConstraint(["working_day_id"], ["working_days.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_working_periods_working_day_id", "working_periods", ["working_day_id"])

    op.create_table(
        "time_slots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("service_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("start_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="available"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("end_datetime > start_datetime", name="ck_time_slots_valid_range"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_time_slots_duration_positive"),
        sa.ForeignKeyConstraint(["provider_id"], ["provider_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["service_id"], ["services.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_time_slots_provider_id", "time_slots", ["provider_id"])
    op.create_index("ix_time_slots_service_id", "time_slots", ["service_id"])
    op.create_index("ix_time_slots_status", "time_slots", ["status"])
    op.create_index("ix_time_slots_is_active", "time_slots", ["is_active"])
    op.create_index(
        "ix_time_slots_provider_start",
        "time_slots",
        ["provider_id", "start_datetime"],
    )
    op.create_index(
        "ix_time_slots_service_start",
        "time_slots",
        ["service_id", "start_datetime"],
    )
    op.create_index(
        "ix_time_slots_available",
        "time_slots",
        ["service_id", "start_datetime"],
        postgresql_where=sa.text("status = 'available' AND is_active = true"),
    )
    op.execute(
        """
        ALTER TABLE time_slots
        ADD CONSTRAINT ex_time_slots_no_overlap
        EXCLUDE USING gist (
            provider_id WITH =,
            tstzrange(start_datetime, end_datetime, '[)') WITH &&
        )
        WHERE (status <> 'expired')
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE time_slots DROP CONSTRAINT IF EXISTS ex_time_slots_no_overlap")
    op.drop_index("ix_time_slots_available", table_name="time_slots")
    op.drop_index("ix_time_slots_service_start", table_name="time_slots")
    op.drop_index("ix_time_slots_provider_start", table_name="time_slots")
    op.drop_index("ix_time_slots_is_active", table_name="time_slots")
    op.drop_index("ix_time_slots_status", table_name="time_slots")
    op.drop_index("ix_time_slots_service_id", table_name="time_slots")
    op.drop_index("ix_time_slots_provider_id", table_name="time_slots")
    op.drop_table("time_slots")
    op.drop_index("ix_working_periods_working_day_id", table_name="working_periods")
    op.drop_table("working_periods")
    op.drop_index("ix_working_days_active", table_name="working_days")
    op.drop_index("ix_working_days_provider_id", table_name="working_days")
    op.drop_table("working_days")
