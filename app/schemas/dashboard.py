from decimal import Decimal
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class RoleCount(BaseSchema):
    role: str
    count: int


class BookingStatusCount(BaseSchema):
    status: str
    count: int


class TopProviderItem(BaseSchema):
    provider_id: UUID
    display_name: str
    booking_count: int
    revenue: Decimal


class TopServiceItem(BaseSchema):
    service_id: UUID
    title: str
    booking_count: int
    average_rating: Decimal


class AdminDashboardStats(BaseSchema):
    total_users: int
    users_by_role: list[RoleCount]
    total_services: int
    active_services: int
    inactive_services: int
    total_bookings: int
    bookings_by_status: list[BookingStatusCount]
    total_revenue: Decimal
    total_payments: int
    top_providers: list[TopProviderItem]
    top_services: list[TopServiceItem]


class ProviderDashboardStats(BaseSchema):
    total_services: int
    active_services: int
    total_bookings: int
    pending_bookings: int
    confirmed_bookings: int
    completed_bookings: int
    total_revenue: Decimal
    upcoming_reservations: int
    average_rating: Decimal
    total_reviews: int
