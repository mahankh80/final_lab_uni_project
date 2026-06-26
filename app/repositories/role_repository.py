from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRole
from app.models.role import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Role)

    async def get_by_name(self, name: UserRole | str) -> Role | None:
        role_name = name.value if isinstance(name, UserRole) else name
        stmt = select(Role).where(Role.name == role_name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
