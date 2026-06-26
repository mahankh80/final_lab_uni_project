"""002_service_catalog

Revision ID: 002_service_catalog
Revises: 001_auth_users
Create Date: 2026-06-14

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_service_catalog"
down_revision: Union[str, None] = "001_auth_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "service_categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("icon", sa.String(length=100), nullable=True),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_service_categories_slug_active",
        "service_categories",
        ["slug"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_service_categories_active",
        "service_categories",
        ["is_active"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "services",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=220), nullable=False),
        sa.Column("short_description", sa.String(length=500), nullable=True),
        sa.Column("full_description", sa.Text(), nullable=True),
        sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="USD"),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("average_rating", sa.Numeric(precision=3, scale=2), nullable=False, server_default="0.00"),
        sa.Column("total_reviews", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_bookings", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("price >= 0", name="ck_services_price_non_negative"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_services_duration_positive"),
        sa.ForeignKeyConstraint(["category_id"], ["service_categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_id"], ["provider_profiles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_services_provider_id", "services", ["provider_id"])
    op.create_index("ix_services_category_id", "services", ["category_id"])
    op.create_index("ix_services_is_active", "services", ["is_active"])
    op.create_index(
        "uq_services_slug_active",
        "services",
        ["slug"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "uq_services_provider_title_active",
        "services",
        ["provider_id", "title"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_services_browse",
        "services",
        ["is_active", "category_id", "price"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index("ix_services_created_at", "services", ["created_at"])
    op.create_index("ix_services_average_rating", "services", ["average_rating"])
    op.create_index("ix_services_total_bookings", "services", ["total_bookings"])
    op.create_index(
        "ix_services_title_search",
        "services",
        ["title"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    categories = sa.table(
        "service_categories",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("title", sa.String()),
        sa.column("slug", sa.String()),
        sa.column("icon", sa.String()),
        sa.column("color", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("is_active", sa.Boolean()),
    )
    op.bulk_insert(
        categories,
        [
            {
                "id": "10000000-0000-4000-8000-000000000001",
                "title": "Health & Wellness",
                "slug": "health-wellness",
                "icon": "heart-pulse",
                "color": "#10B981",
                "description": "Medical, fitness, and wellness services",
                "is_active": True,
            },
            {
                "id": "10000000-0000-4000-8000-000000000002",
                "title": "Education & Tutoring",
                "slug": "education-tutoring",
                "icon": "book-open",
                "color": "#3B82F6",
                "description": "Academic tutoring and training services",
                "is_active": True,
            },
            {
                "id": "10000000-0000-4000-8000-000000000003",
                "title": "Home Services",
                "slug": "home-services",
                "icon": "home",
                "color": "#F59E0B",
                "description": "Cleaning, repairs, and home maintenance",
                "is_active": True,
            },
            {
                "id": "10000000-0000-4000-8000-000000000004",
                "title": "Beauty & Personal Care",
                "slug": "beauty-personal-care",
                "icon": "sparkles",
                "color": "#EC4899",
                "description": "Salon, spa, and personal grooming services",
                "is_active": True,
            },
            {
                "id": "10000000-0000-4000-8000-000000000005",
                "title": "Technology & IT",
                "slug": "technology-it",
                "icon": "cpu",
                "color": "#6366F1",
                "description": "Software, hardware, and IT support services",
                "is_active": True,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_services_title_search", table_name="services")
    op.drop_index("ix_services_total_bookings", table_name="services")
    op.drop_index("ix_services_average_rating", table_name="services")
    op.drop_index("ix_services_created_at", table_name="services")
    op.drop_index("ix_services_browse", table_name="services")
    op.drop_index("uq_services_provider_title_active", table_name="services")
    op.drop_index("uq_services_slug_active", table_name="services")
    op.drop_index("ix_services_is_active", table_name="services")
    op.drop_index("ix_services_category_id", table_name="services")
    op.drop_index("ix_services_provider_id", table_name="services")
    op.drop_table("services")
    op.drop_index("ix_service_categories_active", table_name="service_categories")
    op.drop_index("uq_service_categories_slug_active", table_name="service_categories")
    op.drop_table("service_categories")
