from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.core.exceptions import ArchitectError
from app.core.logger import get_logger
from app.schemas.agent_spec import AgentSpec
from app.services.builder.tool_registry import ToolRegistry

logger = get_logger(__name__)

ARCHITECT_PROMPT = """You design agents for the deepagents framework.

A deep agent is a main agent that plans its work, keeps notes in a virtual file system
and can delegate focused tasks to subagents. Each subagent runs in isolation with its own
instructions and tools and returns one report to the main agent.

Design rules:
- Add a subagent only when a task benefits from isolation or a different expertise.
  Simple agents need zero subagents. Never more than four.
- Subagent names are kebab-case and describe the role, e.g. source-finder.
- A subagent description tells the main agent when to delegate to it.
- Instructions are full system prompts in second person: role, step by step method,
  quality bar and the exact shape of the output. Main agent instructions also say when
  to delegate to each subagent.
- Use only tools from this catalog, and give each agent only the tools it needs:
{catalog}
- When an agent should hand the user a report, brief, plan, article or any other
  deliverable, give that agent write_document so the result is saved for the user. When the
  deliverable is a table or data to work with, give it write_spreadsheet instead.
  If a subagent saves it, the main agent instructions say that subagent saves the
  document, so the main agent never tries to save it again.
- Turn planning on for multi step work.
- Write everything in the language of the user's request."""

REVISE_PROMPT = """Here is the current agent as JSON:
{spec}

Apply this change and return the complete updated agent. Keep every part the change
does not touch exactly as it is.

Change: {request}"""


class AgentArchitect:
    def __init__(self, llm: BaseChatModel, registry: ToolRegistry) -> None:
        self._llm = llm
        self._registry = registry

    async def design(self, prompt: str) -> AgentSpec:
        return await self._ask([self._system_message(), HumanMessage(prompt)])

    async def revise(self, spec: AgentSpec, request: str) -> AgentSpec:
        message = REVISE_PROMPT.format(spec=spec.model_dump_json(indent=2), request=request)
        return await self._ask([self._system_message(), HumanMessage(message)])

    def _system_message(self) -> SystemMessage:
        catalog = "\n".join(f"  - {t.name}: {t.description}" for t in self._registry.catalog())
        return SystemMessage(ARCHITECT_PROMPT.format(catalog=catalog))

    async def _ask(self, messages: list[BaseMessage]) -> AgentSpec:
        try:
            result: Any = await self._llm.with_structured_output(AgentSpec).ainvoke(messages)
        except Exception as exc:
            logger.exception("architect call failed")
            raise ArchitectError(f"The model could not design this agent: {exc}") from exc
        return self._registry.drop_unknown(AgentSpec.model_validate(result))
