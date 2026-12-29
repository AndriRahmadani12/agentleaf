import pytest
from pydantic import ValidationError

from tests.conftest import make_spec


def test_subagent_name_is_slugified() -> None:
    spec = make_spec(
        subagents=[{"name": "Web Researcher!", "description": "d", "instructions": "i", "tools": []}]
    )
    assert spec.subagents[0].name == "web-researcher"


def test_duplicate_subagents_are_rejected() -> None:
    sub = {"name": "writer", "description": "d", "instructions": "i", "tools": []}
    with pytest.raises(ValidationError, match="these repeat: writer"):
        make_spec(subagents=[sub, sub])


def test_blank_subagent_instructions_are_rejected() -> None:
    with pytest.raises(ValidationError, match="Write at least a sentence"):
        make_spec(subagents=[{"name": "writer", "description": "d", "instructions": "  ", "tools": []}])


def test_all_tools_unions_main_and_subagents() -> None:
    assert make_spec().all_tools() == {"current_time", "wikipedia_search"}


def test_agent_name_must_fit_its_column() -> None:
    assert make_spec(name="a" * 120).name == "a" * 120
    with pytest.raises(ValidationError, match="keep it to 120 characters"):
        make_spec(name="a" * 121)
