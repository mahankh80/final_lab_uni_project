from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import ServiceSortOption, UserRole
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.service import Service
from app.models.user import User
from app.repositories.service_category_repository import ServiceCategoryRepository
from app.repositories.service_repository import ServiceRepository, ServiceSearchFilters
from app.schemas.common import PaginatedResponse
from app.schemas.service import (
    CategorySummary,
    ProviderSummary,
    ServiceCreateRequest,
    ServiceDetailResponse,
    ServiceListQuery,
    ServiceUpdateRequest,
)
from app.utils.files import delete_service_image_file, save_service_image
from app.utils.slug import slugify

settings = get_settings()


class ServiceManagementService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.service_repo = ServiceRepository(session)
        self.category_repo = ServiceCategoryRepository(session)

    async def create_service(self, user: User, data: ServiceCreateRequest) -> ServiceDetailResponse:
        self._ensure_provider(user)
        provider = self._require_provider_profile(user)

        await self._validate_category(data.category_id)
        await self._ensure_unique_title(provider.id, data.title)

        base_slug = slugify(data.slug or data.title)
        unique_slug = await self.service_repo.generate_unique_slug(base_slug)

        service = Service(
            provider_id=provider.id,
            category_id=data.category_id,
            title=data.title.strip(),
            slug=unique_slug,
            short_description=data.short_description,
            full_description=data.full_description,
            price=data.price,
            duration_minutes=data.duration_minutes,
            currency=data.currency,
            is_active=data.is_active,
        )
        await self.service_repo.add(service)

        loaded = await self.service_repo.get_by_id_with_relations(service.id)
        if loaded is None:
            raise BadRequestException(message="Failed to create service.")
        return self.build_detail_response(loaded)

    async def update_service(
        self,
        user: User,
        service_id: UUID,
        data: ServiceUpdateRequest,
    ) -> ServiceDetailResponse:
        service = await self._get_service_or_404(service_id)
        self._ensure_can_modify(user, service)

        if data.category_id is not None:
            await self._validate_category(data.category_id)
            service.category_id = data.category_id

        if data.title is not None:
            await self._ensure_unique_title(service.provider_id, data.title, exclude_id=service.id)
            service.title = data.title.strip()

        if data.slug is not None:
            base_slug = slugify(data.slug)
            if base_slug != service.slug:
                service.slug = await self.service_repo.generate_unique_slug(
                    base_slug,
                    exclude_id=service.id,
                )

        if data.short_description is not None:
            service.short_description = data.short_description
        if data.full_description is not None:
            service.full_description = data.full_description
        if data.price is not None:
            service.price = data.price
        if data.duration_minutes is not None:
            service.duration_minutes = data.duration_minutes
        if data.currency is not None:
            service.currency = data.currency
        if data.is_active is not None:
            if not self._is_admin(user):
                raise ForbiddenException(message="Only administrators can change service activation status.")
            service.is_active = data.is_active

        await self.session.flush()
        loaded = await self.service_repo.get_by_id_with_relations(service.id)
        if loaded is None:
            raise NotFoundException(message="Service not found.")
        return self.build_detail_response(loaded)

    async def delete_service(self, user: User, service_id: UUID) -> None:
        service = await self._get_service_or_404(service_id, include_deleted=False)
        self._ensure_can_modify(user, service)

        service.deleted_at = datetime.now(UTC)
        service.is_active = False
        await self.session.flush()

    async def upload_service_image(
        self,
        user: User,
        service_id: UUID,
        file: UploadFile,
    ) -> ServiceDetailResponse:
        service = await self._get_service_or_404(service_id)
        self._ensure_can_modify(user, service)

        delete_service_image_file(service.image_url)
        service.image_url = await save_service_image(file, service_id=service.id)
        await self.session.flush()

        loaded = await self.service_repo.get_by_id_with_relations(service.id)
        if loaded is None:
            raise NotFoundException(message="Service not found.")
        return self.build_detail_response(loaded)

    async def get_service(self, user: User | None, service_id: UUID) -> ServiceDetailResponse:
        service = await self._get_service_or_404(service_id, include_deleted=self._is_admin(user))
        self._ensure_can_view(user, service)
        return self.build_detail_response(service)

    async def list_services(
        self,
        user: User | None,
        query: ServiceListQuery,
    ) -> PaginatedResponse[ServiceDetailResponse]:
        filters = self._build_filters(user, query)
        offset = (query.page - 1) * query.size
        services, total = await self.service_repo.search(
            filters,
            sort_by=query.sort_by,
            offset=offset,
            limit=query.size,
        )

        pages = (total + query.size - 1) // query.size if total else 0
        return PaginatedResponse(
            items=[self.build_detail_response(service) for service in services],
            total=total,
            page=query.page,
            size=query.size,
            pages=pages,
        )

    async def list_my_services(
        self,
        user: User,
        query: ServiceListQuery,
    ) -> PaginatedResponse[ServiceDetailResponse]:
        self._ensure_provider(user)
        provider = self._require_provider_profile(user)

        my_query = query.model_copy(
            update={
                "only_active": False,
                "include_inactive": True,
                "provider_id": provider.id,
            }
        )
        return await self.list_services(user, my_query)

    async def activate_service(self, user: User, service_id: UUID) -> ServiceDetailResponse:
        self._ensure_admin(user)
        service = await self._get_service_or_404(service_id, include_deleted=True)
        if service.is_deleted:
            raise BadRequestException(message="Cannot activate a deleted service.")
        service.is_active = True
        await self.session.flush()
        loaded = await self.service_repo.get_by_id_with_relations(service.id)
        if loaded is None:
            raise NotFoundException(message="Service not found.")
        return self.build_detail_response(loaded)

    async def deactivate_service(self, user: User, service_id: UUID) -> ServiceDetailResponse:
        self._ensure_admin(user)
        service = await self._get_service_or_404(service_id, include_deleted=True)
        if service.is_deleted:
            raise BadRequestException(message="Cannot deactivate a deleted service.")
        service.is_active = False
        await self.session.flush()
        loaded = await self.service_repo.get_by_id_with_relations(service.id)
        if loaded is None:
            raise NotFoundException(message="Service not found.")
        return self.build_detail_response(loaded)

    async def _get_service_or_404(
        self,
        service_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> Service:
        service = await self.service_repo.get_by_id_with_relations(service_id)
        if service is None:
            raise NotFoundException(message="Service not found.")
        if service.is_deleted and not include_deleted:
            raise NotFoundException(message="Service not found.")
        return service

    async def _validate_category(self, category_id: UUID) -> None:
        category = await self.category_repo.get_active_by_id(category_id)
        if category is None:
            raise BadRequestException(
                message="Selected category does not exist or is inactive.",
                details={"field": "category_id"},
            )

    async def _ensure_unique_title(
        self,
        provider_id: UUID,
        title: str,
        *,
        exclude_id: UUID | None = None,
    ) -> None:
        if await self.service_repo.title_exists_for_provider(provider_id, title, exclude_id=exclude_id):
            raise ConflictException(
                message="You already have a service with this title.",
                details={"field": "title"},
            )

    def _build_filters(self, user: User | None, query: ServiceListQuery) -> ServiceSearchFilters:
        is_admin = self._is_admin(user)
        only_active = query.only_active

        if is_admin and query.include_inactive:
            only_active = False
        elif user is None or UserRole.CUSTOMER.value in user.role_names:
            only_active = True

        if query.min_price is not None and query.max_price is not None and query.min_price > query.max_price:
            raise BadRequestException(message="min_price cannot be greater than max_price.")

        return ServiceSearchFilters(
            title=query.title,
            category_id=query.category_id,
            provider_id=query.provider_id,
            provider_name=query.provider_name,
            min_price=query.min_price,
            max_price=query.max_price,
            min_rating=query.min_rating,
            max_duration=query.max_duration,
            only_active=only_active,
            include_deleted=False,
        )

    def _ensure_can_view(self, user: User | None, service: Service) -> None:
        if service.is_deleted and not self._is_admin(user):
            raise NotFoundException(message="Service not found.")

        if service.is_active:
            return

        if user is None:
            raise NotFoundException(message="Service not found.")

        if self._is_admin(user):
            return

        provider = self._get_provider_profile(user)
        if provider and provider.id == service.provider_id:
            return

        raise NotFoundException(message="Service not found.")

    def _ensure_can_modify(self, user: User, service: Service) -> None:
        if self._is_admin(user):
            return

        provider = self._require_provider_profile(user)
        if provider.id != service.provider_id:
            raise ForbiddenException(message="You do not have permission to modify this service.")

    @staticmethod
    def _is_admin(user: User | None) -> bool:
        return user is not None and UserRole.ADMIN.value in user.role_names

    @staticmethod
    def _ensure_provider(user: User) -> None:
        if UserRole.PROVIDER.value not in user.role_names:
            raise ForbiddenException(message="Only service providers can perform this action.")

    @staticmethod
    def _ensure_admin(user: User) -> None:
        if UserRole.ADMIN.value not in user.role_names:
            raise ForbiddenException(message="Administrator privileges required.")

    @staticmethod
    def _require_provider_profile(user: User):
        profile = ServiceManagementService._get_provider_profile(user)
        if profile is None:
            raise BadRequestException(message="Provider profile is not configured.")
        return profile

    @staticmethod
    def _get_provider_profile(user: User):
        return user.provider_profile

    @staticmethod
    def build_detail_response(service: Service) -> ServiceDetailResponse:
        image_url = service.image_url or settings.default_service_image_url
        return ServiceDetailResponse(
            id=service.id,
            provider_id=service.provider_id,
            category_id=service.category_id,
            title=service.title,
            slug=service.slug,
            short_description=service.short_description,
            full_description=service.full_description,
            price=service.price,
            duration_minutes=service.duration_minutes,
            currency=service.currency,
            image_url=image_url,
            is_active=service.is_active,
            average_rating=service.average_rating,
            total_reviews=service.total_reviews,
            total_bookings=service.total_bookings,
            is_bookable=service.is_bookable,
            category=CategorySummary.model_validate(service.category),
            provider=ProviderSummary(
                id=service.provider.id,
                display_name=service.provider.display_name,
            ),
            created_at=service.created_at,
            updated_at=service.updated_at,
        )
