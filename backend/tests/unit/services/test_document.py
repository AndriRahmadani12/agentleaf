from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import DocumentKind
from app.core.exceptions import DocumentNotFoundError
from app.models import Agent
from app.repositories.document import DocumentRepository
from app.services.document import DocumentService


@pytest.fixture
def document_service(session: AsyncSession) -> DocumentService:
    return DocumentService(session, DocumentRepository(session))


@pytest.fixture
async def agent(session: AsyncSession) -> Agent:
    stored = Agent(name="a", description="", prompt="p", spec={}, layout={})
    session.add(stored)
    await session.commit()
    return stored


async def test_save_creates_a_document(document_service: DocumentService, agent: Agent) -> None:
    doc = await document_service.save(agent.id, "t1", "  Brief  ", "# Hi", "writer")
    assert (doc.title, doc.content, doc.author) == ("Brief", "# Hi", "writer")


async def test_same_title_in_same_thread_replaces(document_service: DocumentService, agent: Agent) -> None:
    first = await document_service.save(agent.id, "t1", "Brief", "v1", None)
    second = await document_service.save(agent.id, "t1", "Brief", "v2", None)
    other_thread = await document_service.save(agent.id, "t2", "Brief", "v1", None)
    assert first.id == second.id and second.content == "v2"
    assert other_thread.id != first.id
    assert len(await document_service.list_for_agent(agent.id)) == 2


async def test_spreadsheet_does_not_replace_a_report_with_the_same_title(
    document_service: DocumentService, agent: Agent
) -> None:
    report = await document_service.save(agent.id, "t1", "Sales", "# Sales", None)
    sheet = await document_service.save(agent.id, "t1", "Sales", "{}", None, DocumentKind.SPREADSHEET)
    assert report.id != sheet.id and report.content == "# Sales"


async def test_blank_title_becomes_untitled(document_service: DocumentService, agent: Agent) -> None:
    assert (await document_service.save(agent.id, "t1", "   ", "x", None)).title == "Untitled"


async def test_get_missing_document_raises(document_service: DocumentService) -> None:
    with pytest.raises(DocumentNotFoundError):
        await document_service.get(uuid4())
