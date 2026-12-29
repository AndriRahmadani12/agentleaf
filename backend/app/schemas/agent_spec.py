import re

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

NON_SLUG = re.compile(r"[^a-z0-9]+")
# the width of the agents.name column
MAX_NAME_CHARS = 120


class SubAgentSpec(BaseModel):
    name: str = Field(
        description="Kebab-case identifier the main agent uses to delegate, e.g. web-researcher."
    )
    description: str = Field(description="One or two sentences telling the main agent when to delegate here.")
    # the architect fills fields in this order, so it knows the tools when it writes the instructions
    tools: list[str] = Field(description="Names of tools from the catalog this subagent may call.")
    instructions: str = Field(description="System prompt for this subagent: role, steps, output format.")
    # picked by the user, hidden from the schema so the architect never makes one up; None means same as the main agent
    model: SkipJsonSchema[str | None] = None

    @field_validator("name")
    @classmethod
    def slugify(cls, value: str) -> str:
        slug = NON_SLUG.sub("-", value.lower()).strip("-")
        if not slug:
            raise ValueError("A subagent needs a name made of letters or digits.")
        return slug

    @field_validator("description", "instructions")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Write at least a sentence here so the agent knows what to do.")
        return value.strip()


class AgentSpec(BaseModel):
    name: str = Field(description="Short human readable name of the agent.")
    description: str = Field(description="One sentence on what the agent does for the user.")
    tools: list[str] = Field(description="Names of tools from the catalog the main agent may call directly.")
    instructions: str = Field(
        description="System prompt for the main agent: goal, how to plan, when to delegate."
    )
    subagents: list[SubAgentSpec] = Field(
        description="Specialists the main agent can delegate to. Can be empty."
    )
    planning: bool = Field(description="Whether the main agent keeps a todo list while it works.")
    # as above, None means the default model
    model: SkipJsonSchema[str | None] = None

    @field_validator("name", "instructions")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("The main agent needs a name and instructions.")
        return value.strip()

    @field_validator("name")
    @classmethod
    def fits(cls, value: str) -> str:
        if len(value) > MAX_NAME_CHARS:
            raise ValueError(f"This name is too long, keep it to {MAX_NAME_CHARS} characters.")
        return value

    @model_validator(mode="after")
    def unique_subagents(self) -> "AgentSpec":
        names = [sub.name for sub in self.subagents]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise ValueError(f"Each subagent needs its own name, these repeat: {', '.join(duplicates)}.")
        return self

    def all_models(self) -> set[str]:
        return {ref for ref in (self.model, *(sub.model for sub in self.subagents)) if ref}

    def with_models_of(self, other: "AgentSpec") -> "AgentSpec":
        """Copies the model choices of `other`, matching subagents by name."""
        chosen = {sub.name: sub.model for sub in other.subagents}
        subagents = [sub.model_copy(update={"model": chosen.get(sub.name)}) for sub in self.subagents]
        return self.model_copy(update={"model": other.model, "subagents": subagents})

    def all_tools(self) -> set[str]:
        return set(self.tools).union(*(sub.tools for sub in self.subagents))
