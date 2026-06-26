from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.role import Role, UserRole
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .where(User.email == email)
            .where(User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_profiles(self, user_id: UUID) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.user_roles).selectinload(UserRole.role),
                selectinload(User.provider_profile),
                selectinload(User.customer_profile),
            )
            .where(User.id == user_id)
            .where(User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email_with_profiles(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.user_roles).selectinload(UserRole.role),
                selectinload(User.provider_profile),
                selectinload(User.customer_profile),
            )
            .where(User.email == email)
            .where(User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        user = await self.get_by_email(email)
        return user is not None

    async def assign_role(self, user: User, role: Role, assigned_by: UUID | None = None) -> UserRole:
        user_role = UserRole(user_id=user.id, role_id=role.id, assigned_by=assigned_by)
        self.session.add(user_role)
        await self.session.flush()
        return user_role
