from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

from deepagents import SubAgent, create_deep_agent
from langchain.agents.middleware import TodoListMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from app.core.logger import get_logger
from app.schemas.agent_spec import AgentSpec
from app.schemas.run import RunEvent
from app.services.builder.events import RunEventMapper
from app.services.builder.tool_registry import ToolRegistry

logger = get_logger(__name__)

RECURSION_LIMIT = 150


class AgentRuntime:
    def __init__(
        self,
        llm: BaseChatModel,
        registry: ToolRegistry,
        checkpointer: BaseCheckpointSaver | None = None,
    ) -> None:
        self._llm = llm
        self._registry = registry
        self._checkpointer = checkpointer or InMemorySaver()

    def build(self, spec: AgentSpec) -> CompiledStateGraph[Any, Any, Any, Any]:
        self._registry.validate(spec)
        subagents: list[SubAgent] = [
            {
                "name": sub.name,
                "description": sub.description,
                "system_prompt": sub.instructions,
                "tools": self._registry.resolve(sub.tools),
            }
            for sub in spec.subagents
        ]
        return create_deep_agent(
            model=self._llm,
            tools=self._registry.resolve(spec.tools),
            system_prompt=spec.instructions,
            subagents=subagents,
            middleware=[TodoListMiddleware()] if spec.planning else [],
            checkpointer=self._checkpointer,
        )

    async def stream(
        self, spec: AgentSpec, message: str, thread_id: str | None = None
    ) -> AsyncIterator[RunEvent]:
        graph = self.build(spec)
        mapper = RunEventMapper()
        config: Any = {
            "configurable": {"thread_id": thread_id or str(uuid4())},
            "recursion_limit": RECURSION_LIMIT,
        }
        try:
            stream: AsyncIterator[Any] = graph.astream(
                {"messages": [HumanMessage(message)]}, config, stream_mode=["updates"], subgraphs=True
            )
            async for namespace, _, chunk in stream:
                for event in mapper.map(namespace, chunk or {}):
                    yield event
        except Exception as exc:
            logger.exception("agent run failed")
            yield RunEvent(type="error", content=f"The run stopped: {exc}")
        yield RunEvent(type="done")
