from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, status
from fastapi.responses import StreamingResponse

from app.api.deps import AgentServiceDep, ConversationServiceDep, DocumentServiceDep, RunServiceDep
from app.schemas.agent import AgentCreate, AgentRead, AgentRevise, AgentSummary, AgentUpdate
from app.schemas.common import ResponseEnvelope
from app.schemas.conversation import ConversationSummary
from app.schemas.document import DocumentSummary
from app.schemas.run import RunCreate

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("")
async def list_agents(service: AgentServiceDep) -> ResponseEnvelope[list[AgentSummary]]:
    agents = await service.list()
    return ResponseEnvelope(data=[AgentSummary.model_validate(a) for a in agents])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_agent(payload: AgentCreate, service: AgentServiceDep) -> ResponseEnvelope[AgentRead]:
    return ResponseEnvelope(data=AgentRead.model_validate(await service.create(payload)))


@router.get("/{agent_id}")
async def get_agent(agent_id: UUID, service: AgentServiceDep) -> ResponseEnvelope[AgentRead]:
    return ResponseEnvelope(data=AgentRead.model_validate(await service.get(agent_id)))


@router.put("/{agent_id}")
async def update_agent(
    agent_id: UUID, payload: AgentUpdate, service: AgentServiceDep
) -> ResponseEnvelope[AgentRead]:
    return ResponseEnvelope(data=AgentRead.model_validate(await service.update(agent_id, payload)))


@router.post("/{agent_id}/revisions")
async def revise_agent(
    agent_id: UUID, payload: AgentRevise, service: AgentServiceDep
) -> ResponseEnvelope[AgentRead]:
    return ResponseEnvelope(data=AgentRead.model_validate(await service.revise(agent_id, payload)))


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(agent_id: UUID, service: AgentServiceDep) -> None:
    await service.delete(agent_id)


@router.post("/{agent_id}/runs")
async def run_agent(agent_id: UUID, payload: RunCreate, service: RunServiceDep) -> StreamingResponse:
    events = await service.start(agent_id, payload)

    async def sse() -> AsyncIterator[str]:
        async for event in events:
            yield event.to_sse()

    return StreamingResponse(sse(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.get("/{agent_id}/conversations")
async def list_agent_conversations(
    agent_id: UUID, agents: AgentServiceDep, conversations: ConversationServiceDep
) -> ResponseEnvelope[list[ConversationSummary]]:
    await agents.get(agent_id)
    found = await conversations.list_for_agent(agent_id)
    return ResponseEnvelope(data=[ConversationSummary.model_validate(c) for c in found])


@router.get("/{agent_id}/documents")
async def list_agent_documents(
    agent_id: UUID, agents: AgentServiceDep, documents: DocumentServiceDep
) -> ResponseEnvelope[list[DocumentSummary]]:
    await agents.get(agent_id)
    found = await documents.list_for_agent(agent_id)
    return ResponseEnvelope(data=[DocumentSummary.model_validate(d) for d in found])
