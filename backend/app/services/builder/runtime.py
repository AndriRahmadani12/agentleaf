from collections.abc import AsyncGenerator, AsyncIterator, Sequence
from typing import Any
from uuid import UUID, uuid4

from deepagents import SubAgent, create_deep_agent
from deepagents.middleware.subagents import GENERAL_PURPOSE_SUBAGENT
from langchain.agents.middleware import TodoListMiddleware
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from app.core.logger import get_logger
from app.schemas.agent_spec import AgentSpec, SubAgentSpec
from app.schemas.run import RunEvent
from app.services.builder.document_tool import DOCUMENT_TOOLS
from app.services.builder.events import DELEGATE_TOOL, RunEventMapper
from app.services.builder.middleware import HideToolsMiddleware, LoopGuardMiddleware
from app.services.builder.model_registry import ModelRegistry
from app.services.builder.tool_registry import ToolRegistry

logger = get_logger(__name__)

RECURSION_LIMIT = 150
SCRATCH_WRITE_TOOLS = ("write_file", "edit_file")

# the user only sees chat answers and saved documents, never the deepagents virtual file system
SCRATCH_NOTE = (
    "\n\nFiles you create with write_file are private scratch space the user cannot open, "
    "so never point the user to a file path."
)
DOCUMENT_NOTE = (
    "\n\nDocuments saved with write_document or write_spreadsheet go straight to the user's Documents tab. {who} "
    "Once a document is saved it is already with the user, so never save it again with write_file. "
    "Keep your final answer to a few sentences: name the document and give its key points, "
    "without pasting the document."
)


class AgentRuntime:
    def __init__(
        self,
        models: ModelRegistry,
        registry: ToolRegistry,
        checkpointer: BaseCheckpointSaver | None = None,
    ) -> None:
        self._models = models
        self._registry = registry
        self._checkpointer = checkpointer or InMemorySaver()

    def build(self, spec: AgentSpec) -> CompiledStateGraph[Any, Any, Any, Any]:
        self._registry.validate(spec)
        return create_deep_agent(
            model=self._models.resolve(spec.model),
            tools=self._registry.resolve(spec.tools),
            system_prompt=self._main_prompt(spec),
            subagents=[self._general_subagent(spec), *(self._subagent(sub) for sub in spec.subagents)],
            middleware=self._main_middleware(spec),
            checkpointer=self._checkpointer,
        )

    def _general_subagent(self, spec: AgentSpec) -> SubAgent:
        """deepagents adds this one by itself, but then without the loop guard."""
        return {
            **GENERAL_PURPOSE_SUBAGENT,
            "tools": self._registry.resolve(spec.tools),
            "middleware": [LoopGuardMiddleware(spec.tools)],
        }

    def _subagent(self, spec: SubAgentSpec) -> SubAgent:
        subagent: SubAgent = {
            "name": spec.name,
            "description": spec.description,
            "system_prompt": spec.instructions + SCRATCH_NOTE,
            "tools": self._registry.resolve(spec.tools),
            "middleware": [LoopGuardMiddleware(spec.tools)],
        }
        if spec.model:
            subagent["model"] = self._models.resolve(spec.model)
        return subagent

    @staticmethod
    def _document_writers(spec: AgentSpec) -> list[str]:
        return [sub.name for sub in spec.subagents if DOCUMENT_TOOLS.intersection(sub.tools)]

    def _main_middleware(self, spec: AgentSpec) -> list[Any]:
        middleware: list[Any] = [LoopGuardMiddleware([*spec.tools, DELEGATE_TOOL])]
        if spec.planning:
            middleware.append(TodoListMiddleware())
        if self._document_writers(spec) and DOCUMENT_TOOLS.isdisjoint(spec.tools):
            # prompts alone did not stop the main agent from "saving" a copy into its private file system
            middleware.append(HideToolsMiddleware(SCRATCH_WRITE_TOOLS))
        return middleware

    @classmethod
    def _main_prompt(cls, spec: AgentSpec) -> str:
        writers = cls._document_writers(spec)
        if own := sorted(DOCUMENT_TOOLS.intersection(spec.tools)):
            who = f"You can save documents yourself with {' and '.join(own)}."
        elif writers:
            who = f"The {', '.join(writers)} subagent saves documents; you cannot, and do not need to."
        else:
            return spec.instructions + SCRATCH_NOTE
        return spec.instructions + SCRATCH_NOTE + DOCUMENT_NOTE.format(who=who)

    async def stream(
        self,
        spec: AgentSpec,
        message: str,
        thread_id: str | None = None,
        agent_id: UUID | None = None,
        history: Sequence[BaseMessage] = (),
    ) -> AsyncGenerator[RunEvent, None]:
        """`history` is only used when the checkpointer no longer knows the thread, e.g. after a restart."""
        graph = self.build(spec)
        mapper = RunEventMapper()
        config: Any = {
            # tools read agent_id and thread_id from here, e.g. to file documents under this agent
            "configurable": {"thread_id": thread_id or str(uuid4()), "agent_id": agent_id and str(agent_id)},
            "recursion_limit": RECURSION_LIMIT,
        }
        try:
            remembered = (await graph.aget_state(config)).values
            messages = [*(() if remembered else history), HumanMessage(message)]
            stream: AsyncIterator[Any] = graph.astream(
                {"messages": messages}, config, stream_mode=["updates"], subgraphs=True
            )
            async for namespace, _, chunk in stream:
                for event in mapper.map(namespace, chunk or {}):
                    yield event
        except Exception as exc:
            logger.exception("agent run failed")
            yield RunEvent(type="error", content=f"The run stopped: {exc}")
        yield RunEvent(type="done")
