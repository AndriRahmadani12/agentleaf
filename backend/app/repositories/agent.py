from collections.abc import Sequence

from app.models.agent import Agent
from app.repositories.base import AsyncRepository


class AgentRepository(AsyncRepository[Agent]):
    model = Agent

    async def list_recent(self) -> Sequence[Agent]:
        return await self.list(Agent.updated_at.desc())
