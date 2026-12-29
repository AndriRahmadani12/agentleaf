from collections.abc import Sequence

from langchain_core.language_models import BaseChatModel

from app.core.exceptions import AgentSpecInvalidError, ModelNotConfiguredError
from app.infrastructures.llm import ModelGateway
from app.models.model_provider import ModelProvider
from app.schemas.agent_spec import AgentSpec
from app.schemas.model_provider import ModelInfo


class ModelRegistry:
    """Turns the model refs stored in agent specs ("provider/model-id") into chat models."""

    def __init__(
        self, providers: Sequence[ModelProvider], gateway: ModelGateway, env_model: BaseChatModel | None
    ) -> None:
        self._gateway = gateway
        self._env_model = env_model
        self._models = {f"{p.name}/{model}": (p, model) for p in providers for model in p.models}
        self.default_ref = next((f"{p.name}/{p.default_model}" for p in providers if p.default_model), None)

    def catalog(self) -> list[ModelInfo]:
        return [ModelInfo(ref=ref, provider=p.name, model=model) for ref, (p, model) in self._models.items()]

    def resolve(self, ref: str | None) -> BaseChatModel:
        ref = ref or self.default_ref
        if ref is None:
            if self._env_model is None:
                raise ModelNotConfiguredError()
            return self._env_model
        self._require({ref})
        provider, model = self._models[ref]
        return self._gateway.build(provider.kind, provider.base_url, provider.api_key, model)

    def validate(self, spec: AgentSpec) -> None:
        self._require(spec.all_models())

    def _require(self, refs: set[str]) -> None:
        if unknown := sorted(refs - self._models.keys()):
            raise AgentSpecInvalidError(
                f"These models are not connected: {', '.join(unknown)}. "
                "Pick another model for this agent, or connect them on the Models page."
            )
