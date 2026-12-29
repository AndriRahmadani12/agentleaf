from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from app.schemas.run import DocumentRef, RunEvent, TodoItem, TokenUsage
from app.services.builder.document_tool import DOCUMENT_TOOLS
from app.services.builder.middleware import STOPPED_TOOL_KEY

DELEGATE_TOOL = "task"
TODO_TOOL = "write_todos"
MAX_RESULT_CHARS = 2000


class RunEventMapper:
    """Turns LangGraph `updates` chunks (streamed with subgraphs=True) into canvas level events.

    Stateful: subagent names are learned from the messages of each subgraph namespace,
    and delegation results are matched to their subagent by tool call ID.
    """

    def __init__(self) -> None:
        self._agent_by_namespace: dict[str, str] = {}
        self._subagent_by_call: dict[str, str] = {}

    def map(self, namespace: tuple[str, ...], chunk: dict[str, Any]) -> list[RunEvent]:
        events: list[RunEvent] = []
        for update in chunk.values():
            if not isinstance(update, dict):
                continue
            for message in self._messages(update):
                events.extend(self._from_message(namespace, message))
            if todos := update.get("todos"):
                todo_items = [TodoItem.model_validate(t) for t in todos]
                events.append(RunEvent(type="plan", agent=self._agent(namespace), todos=todo_items))
        return events

    @staticmethod
    def _messages(update: dict[str, Any]) -> list[BaseMessage]:
        messages = update.get("messages") or []
        messages = getattr(messages, "value", messages)
        return messages if isinstance(messages, list) else []

    def _agent(self, namespace: tuple[str, ...]) -> str | None:
        return self._agent_by_namespace.get(namespace[0]) if namespace else None

    def _from_message(self, namespace: tuple[str, ...], message: BaseMessage) -> list[RunEvent]:
        if namespace and isinstance(message, AIMessage) and message.name:
            self._agent_by_namespace[namespace[0]] = message.name
        if isinstance(message, AIMessage):
            return self._from_ai(namespace, message)
        if isinstance(message, ToolMessage):
            return self._from_tool(namespace, message)
        return []

    def _from_ai(self, namespace: tuple[str, ...], message: AIMessage) -> list[RunEvent]:
        agent = self._agent(namespace)
        if tool := message.response_metadata.get(STOPPED_TOOL_KEY):
            return [RunEvent(type="stopped", agent=agent, tool=tool, content=message.text)]
        events = []
        if used := message.usage_metadata:
            usage = TokenUsage(input=used["input_tokens"], output=used["output_tokens"])
            events.append(RunEvent(type="usage", agent=agent, usage=usage))
        if message.text.strip() and not message.tool_calls:
            # a subagent's closing text comes back again as the delegation report, so only the root reports it
            if not namespace:
                events.append(RunEvent(type="answer", agent=agent, content=message.text))
        elif message.text.strip():
            events.append(RunEvent(type="message", agent=agent, content=message.text))
        for call in message.tool_calls:
            if call["name"] == DELEGATE_TOOL:
                subagent = str(call["args"].get("subagent_type", ""))
                self._subagent_by_call[call["id"] or ""] = subagent
                description = str(call["args"].get("description", ""))
                events.append(RunEvent(type="delegate", agent=agent, subagent=subagent, content=description))
            elif call["name"] != TODO_TOOL:
                events.append(RunEvent(type="tool_call", agent=agent, tool=call["name"], args=call["args"]))
        return events

    def _from_tool(self, namespace: tuple[str, ...], message: ToolMessage) -> list[RunEvent]:
        if message.name == TODO_TOOL:
            return []
        if message.name == DELEGATE_TOOL:
            subagent = self._subagent_by_call.pop(message.tool_call_id, None)
            return [
                RunEvent(type="report", agent=self._agent(namespace), subagent=subagent, content=message.text)
            ]
        if message.name in DOCUMENT_TOOLS and isinstance(message.artifact, dict):
            document = DocumentRef.model_validate(message.artifact)
            return [
                RunEvent(type="document", agent=self._agent(namespace), tool=message.name, document=document)
            ]
        content = message.text[:MAX_RESULT_CHARS]
        return [
            RunEvent(type="tool_result", agent=self._agent(namespace), tool=message.name, content=content)
        ]
