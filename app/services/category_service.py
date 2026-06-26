from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, NotFoundException
from app.models.service_category import ServiceCategory
from app.repositories.service_category_repository import ServiceCategoryRepository
from app.schemas.category import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
)
from app.utils.slug import slugify


class CategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.category_repo = ServiceCategoryRepository(session)

    async def list_active_categories(self) -> list[CategoryResponse]:
        categories = await self.category_repo.list_active()
        return [self.build_response(category) for category in categories]

    async def list_all_categories(self, *, include_inactive: bool = True) -> list[CategoryResponse]:
        categories = await self.category_repo.list_all(include_inactive=include_inactive)
        return [self.build_response(category) for category in categories]

    async def get_category(self, category_id: UUID) -> CategoryResponse:
        category = await self.category_repo.get_by_id_including_inactive(category_id)
        if category is None:
            raise NotFoundException(message="Category not found.")
        return self.build_response(category)

    async def get_public_category(self, category_id: UUID) -> CategoryResponse:
        category = await self.category_repo.get_active_by_id(category_id)
        if category is None:
            raise NotFoundException(message="Category not found.")
        return self.build_response(category)

    async def create_category(self, data: CategoryCreateRequest) -> CategoryResponse:
        slug = data.slug or slugify(data.title)
        if await self._slug_exists(slug):
            raise ConflictException(message="Category slug already exists.", details={"slug": slug})

        category = ServiceCategory(
            title=data.title,
            slug=slug,
            icon=data.icon,
            color=data.color,
            description=data.description,
            is_active=data.is_active,
        )
        await self.category_repo.add(category)
        return self.build_response(category)

    async def update_category(self, category_id: UUID, data: CategoryUpdateRequest) -> CategoryResponse:
        category = await self.category_repo.get_by_id_including_inactive(category_id)
        if category is None or category.is_deleted:
            raise NotFoundException(message="Category not found.")

        if data.title is not None:
            category.title = data.title
        if data.slug is not None:
            if await self._slug_exists(data.slug, exclude_id=category.id):
                raise ConflictException(message="Category slug already exists.", details={"slug": data.slug})
            category.slug = data.slug
        if data.icon is not None:
            category.icon = data.icon
        if data.color is not None:
            category.color = data.color
        if data.description is not None:
            category.description = data.description
        if data.is_active is not None:
            category.is_active = data.is_active

        await self.session.flush()
        return self.build_response(category)

    async def delete_category(self, category_id: UUID) -> None:
        category = await self.category_repo.get_by_id_including_inactive(category_id)
        if category is None or category.is_deleted:
            raise NotFoundException(message="Category not found.")
        category.deleted_at = datetime.now(UTC)
        await self.session.flush()

    async def _slug_exists(self, slug: str, *, exclude_id: UUID | None = None) -> bool:
        stmt = select(ServiceCategory.id).where(ServiceCategory.slug == slug).where(
            ServiceCategory.deleted_at.is_(None)
        )
        if exclude_id is not None:
            stmt = stmt.where(ServiceCategory.id != exclude_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    @staticmethod
    def build_response(category) -> CategoryResponse:
        return CategoryResponse(
            id=category.id,
            title=category.title,
            slug=category.slug,
            icon=category.icon,
            color=category.color,
            description=category.description,
            is_active=category.is_active,
            created_at=category.created_at,
        )
