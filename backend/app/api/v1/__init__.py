from fastapi import APIRouter

from app.api.v1 import agents, conversations, documents, health, mcp_servers, model_providers, models, tools

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(tools.router)
api_router.include_router(agents.router)
api_router.include_router(conversations.router)
api_router.include_router(documents.router)
api_router.include_router(mcp_servers.router)
api_router.include_router(model_providers.router)
api_router.include_router(models.router)
