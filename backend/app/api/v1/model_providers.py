from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import ModelProviderServiceDep
from app.schemas.common import ResponseEnvelope
from app.schemas.model_provider import ModelAdd, ModelProviderCreate, ModelProviderRead

router = APIRouter(prefix="/model-providers", tags=["models"])


@router.get("")
async def list_model_providers(service: ModelProviderServiceDep) -> ResponseEnvelope[list[ModelProviderRead]]:
    return ResponseEnvelope(data=[ModelProviderRead.model_validate(p) for p in await service.list()])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_model_provider(
    payload: ModelProviderCreate, service: ModelProviderServiceDep
) -> ResponseEnvelope[ModelProviderRead]:
    return ResponseEnvelope(data=ModelProviderRead.model_validate(await service.create(payload)))


@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model_provider(provider_id: UUID, service: ModelProviderServiceDep) -> None:
    await service.delete(provider_id)


@router.get("/{provider_id}/offered-models")
async def list_offered_models(
    provider_id: UUID, service: ModelProviderServiceDep
) -> ResponseEnvelope[list[str]]:
    return ResponseEnvelope(data=list(await service.offered(provider_id)))


@router.post("/{provider_id}/models")
async def add_model(
    provider_id: UUID, payload: ModelAdd, service: ModelProviderServiceDep
) -> ResponseEnvelope[ModelProviderRead]:
    return ResponseEnvelope(
        data=ModelProviderRead.model_validate(await service.add_model(provider_id, payload.model))
    )


# model IDs may contain slashes
@router.delete("/{provider_id}/models/{model:path}")
async def remove_model(
    provider_id: UUID, model: str, service: ModelProviderServiceDep
) -> ResponseEnvelope[ModelProviderRead]:
    return ResponseEnvelope(
        data=ModelProviderRead.model_validate(await service.remove_model(provider_id, model))
    )
