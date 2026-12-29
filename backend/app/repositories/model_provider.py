from collections.abc import Sequence

from sqlalchemy import select

from app.models.model_provider import ModelProvider
from app.repositories.base import AsyncRepository


class ModelProviderRepository(AsyncRepository[ModelProvider]):
    model = ModelProvider

    async def find_by_name(self, name: str) -> ModelProvider | None:
        return await self.session.scalar(select(ModelProvider).where(ModelProvider.name == name))

    async def list_by_name(self) -> Sequence[ModelProvider]:
        return await self.list(ModelProvider.name)
