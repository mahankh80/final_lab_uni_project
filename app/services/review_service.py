from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import BookingStatus, NotificationType, UserRole
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.review import Review
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.common import PaginatedResponse
from app.schemas.review import CreateReviewRequest, ReviewListQuery, ReviewResponse
from app.services.notification_service import NotificationService


class ReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.review_repo = ReviewRepository(session)
        self.booking_repo = BookingRepository(session)
        self.service_repo = ServiceRepository(session)
        self.notification_service = NotificationService(session)

    async def create_review(self, user: User, data: CreateReviewRequest) -> ReviewResponse:
        self._ensure_customer(user)
        customer = user.customer_profile
        if customer is None:
            raise ForbiddenException(message="Customer profile is required.")

        booking = await self.booking_repo.get_by_id_with_relations(data.booking_id)
        if booking is None:
            raise NotFoundException(message="Booking not found.")

        if booking.customer_id != customer.id:
            raise ForbiddenException(message="You can only review your own bookings.")

        if booking.status != BookingStatus.COMPLETED:
            raise BadRequestException(message="Only completed bookings can be reviewed.")

        existing = await self.review_repo.get_by_booking_id(booking.id)
        if existing is not None:
            raise ConflictException(message="This booking has already been reviewed.")

        review = Review(
            booking_id=booking.id,
            customer_id=customer.id,
            service_id=booking.service_id,
            provider_id=booking.provider_id,
            rating=data.rating,
            comment=data.comment,
        )
        await self.review_repo.add(review)
        await self._update_service_rating(booking.service_id)

        loaded = await self.review_repo.get_by_id_with_relations(review.id)
        if loaded is None:
            raise BadRequestException(message="Failed to create review.")

        await self.notification_service.notify_user(
            user_id=booking.provider.user_id,
            title="نظر جدید",
            message=f"یک نظر {data.rating} ستاره برای خدمت «{booking.service.title}» ثبت شد.",
            notification_type=NotificationType.REVIEW,
            payload={"review_id": str(review.id), "service_id": str(booking.service_id)},
        )

        return self.build_response(loaded)

    async def list_service_reviews(
        self,
        service_id: UUID,
        query: ReviewListQuery,
    ) -> PaginatedResponse[ReviewResponse]:
        service = await self.service_repo.get_by_id(service_id)
        if service is None or service.is_deleted:
            raise NotFoundException(message="Service not found.")

        offset = (query.page - 1) * query.size
        reviews, total = await self.review_repo.list_by_service(
            service_id,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(review) for review in reviews],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def list_my_reviews(
        self,
        user: User,
        query: ReviewListQuery,
    ) -> PaginatedResponse[ReviewResponse]:
        self._ensure_customer(user)
        customer = user.customer_profile
        if customer is None:
            raise ForbiddenException(message="Customer profile is required.")

        offset = (query.page - 1) * query.size
        reviews, total = await self.review_repo.list_by_customer(
            customer.id,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(review) for review in reviews],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def _update_service_rating(self, service_id: UUID) -> None:
        reviews, total = await self.review_repo.list_by_service(service_id, offset=0, limit=10_000)
        service = await self.service_repo.get_by_id(service_id)
        if service is None:
            return

        if total == 0:
            service.average_rating = Decimal("0.00")
            service.total_reviews = 0
        else:
            average = sum(review.rating for review in reviews) / total
            service.average_rating = Decimal(str(average)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            service.total_reviews = total
        await self.session.flush()

    @staticmethod
    def build_response(review: Review) -> ReviewResponse:
        return ReviewResponse(
            id=review.id,
            booking_id=review.booking_id,
            customer_id=review.customer_id,
            customer_name=review.customer.display_name,
            service_id=review.service_id,
            service_title=review.service.title,
            provider_id=review.provider_id,
            rating=review.rating,
            comment=review.comment,
            is_visible=review.is_visible,
            created_at=review.created_at,
            updated_at=review.updated_at,
        )

    @staticmethod
    def _ensure_customer(user: User) -> None:
        if UserRole.CUSTOMER.value not in user.role_names:
            raise ForbiddenException(message="Customer access is required.")

    async def delete_review_admin(self, review_id: UUID) -> None:
        from datetime import UTC, datetime

        review = await self.review_repo.get_by_id_with_relations(review_id)
        if review is None:
            raise NotFoundException(message="Review not found.")
        service_id = review.service_id
        review.deleted_at = datetime.now(UTC)
        review.is_visible = False
        await self.session.flush()
        await self._update_service_rating(service_id)

    async def list_provider_reviews(
        self,
        user: User,
        query: ReviewListQuery,
    ) -> PaginatedResponse[ReviewResponse]:
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Provider access is required.")
        provider = user.provider_profile
        if provider is None:
            raise ForbiddenException(message="Provider profile is required.")

        offset = (query.page - 1) * query.size
        reviews, total = await self.review_repo.list_by_provider(
            provider.id,
            offset=offset,
            limit=query.size,
        )
        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_response(review) for review in reviews],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )
