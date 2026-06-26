"""Persian titles for service categories

Revision ID: 008_category_persian_titles
Revises: 007_booking_slot_partial_unique
Create Date: 2026-06-26
"""

from alembic import op

revision = "008_category_persian_titles"
down_revision = "007_booking_slot_partial_unique"
branch_labels = None
depends_on = None

CATEGORY_UPDATES = [
    (
        "10000000-0000-4000-8000-000000000001",
        "سلامت و تندرستی",
        "خدمات پزشکی، ورزشی و سلامتی",
    ),
    (
        "10000000-0000-4000-8000-000000000002",
        "آموزش و تدریس",
        "خدمات آموزشی، مهارتی و تقویتی",
    ),
    (
        "10000000-0000-4000-8000-000000000003",
        "خدمات منزل",
        "نظافت، تعمیرات و نگهداری منزل",
    ),
    (
        "10000000-0000-4000-8000-000000000004",
        "زیبایی و مراقبت شخصی",
        "آرایشگاه، اسپا و مراقبت ظاهری",
    ),
    (
        "10000000-0000-4000-8000-000000000005",
        "فناوری و فناوری اطلاعات",
        "نرم‌افزار، سخت‌افزار و پشتیبانی فنی",
    ),
]


def upgrade() -> None:
    for category_id, title, description in CATEGORY_UPDATES:
        op.execute(
            f"""
            UPDATE service_categories
            SET title = '{title}', description = '{description}'
            WHERE id = '{category_id}'
            """
        )


def downgrade() -> None:
    english = [
        (
            "10000000-0000-4000-8000-000000000001",
            "Health & Wellness",
            "Medical, fitness, and wellness services",
        ),
        (
            "10000000-0000-4000-8000-000000000002",
            "Education & Tutoring",
            "Academic tutoring and training services",
        ),
        (
            "10000000-0000-4000-8000-000000000003",
            "Home Services",
            "Cleaning, repairs, and home maintenance",
        ),
        (
            "10000000-0000-4000-8000-000000000004",
            "Beauty & Personal Care",
            "Salon, spa, and personal grooming services",
        ),
        (
            "10000000-0000-4000-8000-000000000005",
            "Technology & IT",
            "Software, hardware, and IT support services",
        ),
    ]
    for category_id, title, description in english:
        op.execute(
            f"""
            UPDATE service_categories
            SET title = '{title}', description = '{description}'
            WHERE id = '{category_id}'
            """
        )
