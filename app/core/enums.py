from enum import IntEnum, StrEnum


class Environment(StrEnum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class UserRole(StrEnum):
    ADMIN = "admin"
    PROVIDER = "provider"
    CUSTOMER = "customer"


class RegisterableRole(StrEnum):
    PROVIDER = "provider"
    CUSTOMER = "customer"


class ServiceSortOption(StrEnum):
    NEWEST = "newest"
    OLDEST = "oldest"
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    MOST_BOOKED = "most_booked"
    HIGHEST_RATED = "highest_rated"


class Weekday(IntEnum):
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class SlotStatus(StrEnum):
    AVAILABLE = "available"
    BOOKED = "booked"
    BLOCKED = "blocked"
    EXPIRED = "expired"


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class PaymentStatus(StrEnum):
    UNPAID = "unpaid"
    PAID = "paid"
    REFUNDED = "refunded"


class PaymentMethod(StrEnum):
    CASH = "cash"
    ONLINE = "online"
    CARD = "card"


class PaymentRecordStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class NotificationType(StrEnum):
    BOOKING = "booking"
    PAYMENT = "payment"
    REVIEW = "review"
    SYSTEM = "system"


class BookingSortOption(StrEnum):
    NEWEST = "newest"
    OLDEST = "oldest"
    SLOT_START_ASC = "slot_start_asc"
    SLOT_START_DESC = "slot_start_desc"
