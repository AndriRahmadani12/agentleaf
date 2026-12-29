from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.agent_spec import AgentSpec


class NodePosition(BaseModel):
    x: float
    y: float


type Layout = dict[str, NodePosition]


class AgentCreate(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)


class AgentRevise(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)


class AgentUpdate(BaseModel):
    spec: AgentSpec | None = None
    layout: Layout | None = None


class AgentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str
    subagent_count: int
    tool_count: int
    tool_names: list[str]
    updated_at: datetime


class AgentRead(AgentSummary):
    prompt: str
    spec: AgentSpec
    layout: Layout
    created_at: datetime
