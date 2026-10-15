from fastapi import APIRouter

from app.api.deps import RegistryDep
from app.schemas.common import ResponseEnvelope
from app.schemas.run import ToolInfo

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("")
async def list_tools(registry: RegistryDep) -> ResponseEnvelope[list[ToolInfo]]:
    return ResponseEnvelope(data=registry.catalog())
