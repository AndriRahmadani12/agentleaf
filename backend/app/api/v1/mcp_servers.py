from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import McpServerServiceDep
from app.schemas.common import ResponseEnvelope
from app.schemas.mcp_server import McpServerCreate, McpServerRead

router = APIRouter(prefix="/mcp-servers", tags=["mcp servers"])


@router.get("")
async def list_mcp_servers(service: McpServerServiceDep) -> ResponseEnvelope[list[McpServerRead]]:
    return ResponseEnvelope(data=[McpServerRead.model_validate(s) for s in await service.list()])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_mcp_server(
    payload: McpServerCreate, service: McpServerServiceDep
) -> ResponseEnvelope[McpServerRead]:
    return ResponseEnvelope(data=McpServerRead.model_validate(await service.create(payload)))


@router.post("/{server_id}/refresh")
async def refresh_mcp_server(
    server_id: UUID, service: McpServerServiceDep
) -> ResponseEnvelope[McpServerRead]:
    return ResponseEnvelope(data=McpServerRead.model_validate(await service.refresh(server_id)))


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mcp_server(server_id: UUID, service: McpServerServiceDep) -> None:
    await service.delete(server_id)
