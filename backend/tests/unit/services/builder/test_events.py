import pytest
from langchain_core.messages import AIMessage, ToolMessage

from app.services.builder import RunEventMapper

SUB_NAMESPACE = ("tools:abc",)


@pytest.fixture
def mapper() -> RunEventMapper:
    return RunEventMapper()


def delegate_call() -> AIMessage:
    call = {"name": "task", "args": {"subagent_type": "fact-finder", "description": "find it"}, "id": "c1"}
    return AIMessage(content="", tool_calls=[call])


def test_delegation_and_report_are_paired(mapper: RunEventMapper) -> None:
    [delegate] = mapper.map((), {"model": {"messages": [delegate_call()]}})
    assert (delegate.type, delegate.subagent, delegate.content) == ("delegate", "fact-finder", "find it")

    [report] = mapper.map((), {"tools": {"messages": [ToolMessage("42", name="task", tool_call_id="c1")]}})
    assert (report.type, report.subagent, report.agent) == ("report", "fact-finder", None)


def test_subagent_events_carry_subagent_name(mapper: RunEventMapper) -> None:
    call = {"name": "calculator", "args": {"expression": "1+1"}, "id": "c2"}
    ai = AIMessage(content="", tool_calls=[call], name="fact-finder")
    [tool_call] = mapper.map(SUB_NAMESPACE, {"model": {"messages": [ai]}})
    [result] = mapper.map(
        SUB_NAMESPACE, {"tools": {"messages": [ToolMessage("2", name="calculator", tool_call_id="c2")]}}
    )
    assert (tool_call.type, tool_call.agent, tool_call.tool) == ("tool_call", "fact-finder", "calculator")
    assert (result.type, result.agent, result.content) == ("tool_result", "fact-finder", "2")


def test_root_text_without_tool_calls_is_the_answer(mapper: RunEventMapper) -> None:
    [answer] = mapper.map((), {"model": {"messages": [AIMessage(content="done")]}})
    assert answer.type == "answer"


def test_subagent_closing_text_is_left_to_the_report(mapper: RunEventMapper) -> None:
    closing = AIMessage(content="final", name="fact-finder")
    assert mapper.map(SUB_NAMESPACE, {"model": {"messages": [closing]}}) == []


def test_text_alongside_tool_calls_is_a_note(mapper: RunEventMapper) -> None:
    call = {"name": "calculator", "args": {"expression": "1"}, "id": "c3"}
    ai = AIMessage(content="checking", tool_calls=[call], name="fact-finder")
    note, _ = mapper.map(SUB_NAMESPACE, {"model": {"messages": [ai]}})
    assert (note.type, note.agent, note.content) == ("message", "fact-finder", "checking")


def test_todos_become_plan_and_todo_tool_is_hidden(mapper: RunEventMapper) -> None:
    call = {"name": "write_todos", "args": {"todos": []}, "id": "t1"}
    assert mapper.map((), {"model": {"messages": [AIMessage(content="", tool_calls=[call])]}}) == []
    update = {
        "messages": [ToolMessage("ok", name="write_todos", tool_call_id="t1")],
        "todos": [{"content": "search", "status": "in_progress"}],
    }
    [plan] = mapper.map((), {"tools": update})
    assert plan.type == "plan" and plan.todos and plan.todos[0].status == "in_progress"


def test_non_dict_updates_are_ignored(mapper: RunEventMapper) -> None:
    assert mapper.map((), {"PatchToolCallsMiddleware.before_agent": None}) == []


def test_saved_document_becomes_a_document_event(mapper: RunEventMapper) -> None:
    artifact = {"id": "42", "title": "Brief"}
    saved = ToolMessage("Saved", name="write_document", tool_call_id="d1", artifact=artifact)
    [event] = mapper.map(SUB_NAMESPACE, {"tools": {"messages": [saved]}})
    assert (event.type, event.agent, event.document and event.document.title) == ("document", None, "Brief")


def test_failed_document_write_stays_a_tool_result(mapper: RunEventMapper) -> None:
    failed = ToolMessage("error: nope", name="write_document", tool_call_id="d2")
    [event] = mapper.map((), {"tools": {"messages": [failed]}})
    assert event.type == "tool_result"


def test_each_model_answer_reports_its_tokens(mapper: RunEventMapper) -> None:
    used = {"input_tokens": 900, "output_tokens": 40, "total_tokens": 940}
    closing = AIMessage(content="final", name="fact-finder", usage_metadata=used)
    [event] = mapper.map(SUB_NAMESPACE, {"model": {"messages": [closing]}})
    assert (event.type, event.agent) == ("usage", "fact-finder")
    assert event.usage and (event.usage.input, event.usage.output) == (900, 40)
