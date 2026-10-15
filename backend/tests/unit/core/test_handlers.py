import pytest

from app.core.handlers import field_label


@pytest.mark.parametrize(
    ("loc", "expected"),
    [
        (("body", "spec", "subagents", 1, "name"), "subagent 2 name"),
        (("body", "spec", "tools", 0), "tool 1"),
        (("body", "prompt"), "prompt"),
        (("body",), ""),
    ],
)
def test_field_label_is_one_based_and_singular(loc: tuple, expected: str) -> None:
    assert field_label(loc) == expected
