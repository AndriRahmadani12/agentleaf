from fastapi import APIRouter, status

from app.api.deps import EnvModelDep, ModelProviderServiceDep, ModelRegistryDep
from app.core.config import get_settings
from app.schemas.common import ResponseEnvelope
from app.schemas.model_provider import DefaultModelUpdate, ModelCatalog

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def list_models(models: ModelRegistryDep, env: EnvModelDep) -> ResponseEnvelope[ModelCatalog]:
    env_model = get_settings().azure_openai_api_model if env else None
    catalog = ModelCatalog(default_ref=models.default_ref, env_model=env_model, models=models.catalog())
    return ResponseEnvelope(data=catalog)


@router.put("/default", status_code=status.HTTP_204_NO_CONTENT)
async def set_default_model(payload: DefaultModelUpdate, service: ModelProviderServiceDep) -> None:
    await service.set_default(payload.ref)
