from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Agent
from app.repositories.document import DocumentRepository
from app.schemas.document import SpreadsheetContent
from app.services.builder import DOCUMENT_TOOL, SPREADSHEET_TOOL, DocumentToolFactory


@pytest.fixture
async def agent(session: AsyncSession) -> Agent:
    stored = Agent(name="a", description="", prompt="p", spec={}, layout={})
    session.add(stored)
    await session.commit()
    return stored


def call(title: str, content: str) -> dict[str, Any]:
    args = {"title": title, "content": content}
    return {"type": "tool_call", "id": "c1", "name": DOCUMENT_TOOL, "args": args}


async def test_tool_saves_document_and_returns_artifact(
    session_factory: async_sessionmaker[AsyncSession], session: AsyncSession, agent: Agent
) -> None:
    tool = DocumentToolFactory(session_factory).build()
    config: Any = {
        "configurable": {"agent_id": str(agent.id), "thread_id": "t1"},
        "metadata": {"lc_agent_name": "writer"},
    }
    message = await tool.ainvoke(call("Brief", "# Hello"), config=config)

    assert message.artifact["title"] == "Brief"
    [stored] = await DocumentRepository(session).list_for_agent(agent.id)
    assert (str(stored.id), stored.content, stored.author) == (message.artifact["id"], "# Hello", "writer")


async def test_spreadsheet_tool_saves_typed_cells(
    session_factory: async_sessionmaker[AsyncSession], session: AsyncSession, agent: Agent
) -> None:
    sheet = {
        "name": "Prices",
        "columns": ["Item", "Price", "Sold"],
        "rows": [["Tea", 1.5, True], ["Mug", 7, None]],
    }
    args = {"title": "Stock", "sheets": [sheet]}
    config: Any = {"configurable": {"agent_id": str(agent.id), "thread_id": "t1"}}
    tool = DocumentToolFactory(session_factory).build_spreadsheet()
    await tool.ainvoke(
        {"type": "tool_call", "id": "c1", "name": SPREADSHEET_TOOL, "args": args}, config=config
    )

    [stored] = await DocumentRepository(session).list_for_agent(agent.id)
    assert stored.kind == "spreadsheet"
    assert SpreadsheetContent.model_validate_json(stored.content).sheets[0].rows == sheet["rows"]


async def test_tool_refuses_outside_a_builder_run(session_factory: async_sessionmaker[AsyncSession]) -> None:
    message = await DocumentToolFactory(session_factory).build().ainvoke(call("Brief", "x"))
    assert message.content.startswith("error:") and message.artifact is None


def test_config_is_hidden_from_the_model(session_factory: async_sessionmaker[AsyncSession]) -> None:
    assert list(DocumentToolFactory(session_factory).build().args) == ["title", "content"]
