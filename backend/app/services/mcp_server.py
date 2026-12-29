from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import McpServerNameTakenError, McpServerNotFoundError
from app.infrastructures.mcp_client import McpClient
from app.models.mcp_server import McpServer
from app.repositories.mcp_server import McpServerRepository
from app.schemas.mcp_server import McpServerCreate, McpToolDefinition


class McpServerService:
    def __init__(self, session: AsyncSession, repository: McpServerRepository, client: McpClient) -> None:
        self._session = session
        self._repository = repository
        self._client = client

    async def list(self) -> Sequence[McpServer]:
        return await self._repository.list_by_name()

    async def create(self, payload: McpServerCreate) -> McpServer:
        if await self._repository.find_by_name(payload.name):
            raise McpServerNameTakenError(payload.name)
        url = str(payload.url)
        token = (payload.token.get_secret_value().strip() if payload.token else "") or None
        server = McpServer(name=payload.name, url=url, token=token, tools=[*await self._discover(url, token)])
        await self._repository.add(server)
        return await self._commit(server)

    async def refresh(self, server_id: UUID) -> McpServer:
        server = await self._get(server_id)
        server.tools = [*await self._discover(server.url, server.token)]
        return await self._commit(server)

    async def delete(self, server_id: UUID) -> None:
        await self._repository.delete(await self._get(server_id))
        await self._session.commit()

    async def _get(self, server_id: UUID) -> McpServer:
        server = await self._repository.get(server_id)
        if server is None:
            raise McpServerNotFoundError(server_id)
        return server

    async def _discover(self, url: str, token: str | None) -> Sequence[dict[str, Any]]:
        return [
            McpToolDefinition(
                name=tool.name, description=tool.description or "", input_schema=tool.input_schema
            ).model_dump()
            for tool in await self._client.list_tools(url, token)
        ]

    async def _commit(self, server: McpServer) -> McpServer:
        await self._session.commit()
        await self._session.refresh(server)
        return server
