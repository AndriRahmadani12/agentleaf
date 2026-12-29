from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ModelNotFoundError, ModelProviderNameTakenError, ModelProviderNotFoundError
from app.infrastructures.llm import ModelGateway
from app.models.model_provider import ModelProvider
from app.repositories.model_provider import ModelProviderRepository
from app.schemas.model_provider import ModelProviderCreate


class ModelProviderService:
    def __init__(
        self, session: AsyncSession, repository: ModelProviderRepository, gateway: ModelGateway
    ) -> None:
        self._session = session
        self._repository = repository
        self._gateway = gateway

    async def list(self) -> Sequence[ModelProvider]:
        return await self._repository.list_by_name()

    async def create(self, payload: ModelProviderCreate) -> ModelProvider:
        if await self._repository.find_by_name(payload.name):
            raise ModelProviderNameTakenError(payload.name)
        base_url = str(payload.base_url).rstrip("/") if payload.base_url else None
        api_key = (payload.api_key.get_secret_value().strip() if payload.api_key else "") or None
        # listing the models is how a wrong address or key shows up before anything is saved
        await self._gateway.list_models(payload.kind, base_url, api_key)
        provider = ModelProvider(
            name=payload.name, kind=payload.kind, base_url=base_url, api_key=api_key, models=[]
        )
        await self._repository.add(provider)
        return await self._commit(provider)

    async def offered(self, provider_id: UUID) -> Sequence[str]:
        provider = await self._get(provider_id)
        return await self._gateway.list_models(provider.kind, provider.base_url, provider.api_key)

    async def add_model(self, provider_id: UUID, model: str) -> ModelProvider:
        provider = await self._get(provider_id)
        model = model.strip()
        if model in provider.models:
            return provider
        llm = self._gateway.build(provider.kind, provider.base_url, provider.api_key, model)
        await self._gateway.check(llm)
        provider.models = sorted([*provider.models, model])
        return await self._commit(provider)

    async def remove_model(self, provider_id: UUID, model: str) -> ModelProvider:
        provider = await self._get(provider_id)
        provider.models = [m for m in provider.models if m != model]
        if provider.default_model == model:
            provider.default_model = None
        return await self._commit(provider)

    async def set_default(self, ref: str | None) -> None:
        """None goes back to the model from backend/.env."""
        providers = await self.list()
        if ref is not None and ref not in {f"{p.name}/{model}" for p in providers for model in p.models}:
            raise ModelNotFoundError(ref)
        for provider in providers:
            name, _, model = (ref or "").partition("/")
            provider.default_model = model if provider.name == name else None
        await self._session.commit()

    async def delete(self, provider_id: UUID) -> None:
        await self._repository.delete(await self._get(provider_id))
        await self._session.commit()

    async def _get(self, provider_id: UUID) -> ModelProvider:
        provider = await self._repository.get(provider_id)
        if provider is None:
            raise ModelProviderNotFoundError(provider_id)
        return provider

    async def _commit(self, provider: ModelProvider) -> ModelProvider:
        await self._session.commit()
        await self._session.refresh(provider)
        return provider
