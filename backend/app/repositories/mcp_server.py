from collections.abc import Sequence

from sqlalchemy import select

from app.models.mcp_server import McpServer
from app.repositories.base import AsyncRepository


class McpServerRepository(AsyncRepository[McpServer]):
    model = McpServer

    async def find_by_name(self, name: str) -> McpServer | None:
        return await self.session.scalar(select(McpServer).where(McpServer.name == name))

    async def list_by_name(self) -> Sequence[McpServer]:
        return await self.list(McpServer.name)
