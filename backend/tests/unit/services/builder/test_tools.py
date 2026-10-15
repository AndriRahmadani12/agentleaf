import pytest

from app.services.builder.tools import PageText, SafeCalculator, calculator


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", 14), ("(12.5 * 4) / 2 ** 2", 12.5), ("-7 // 2", -4), ("10 % 3", 1)],
)
def test_calculator_evaluates_arithmetic(expression: str, expected: float) -> None:
    assert SafeCalculator().evaluate(expression) == expected


def test_calculator_rejects_names() -> None:
    with pytest.raises(ValueError, match="Unsupported expression"):
        SafeCalculator().evaluate("__import__('os')")


def test_calculator_tool_reports_errors_as_text() -> None:
    assert calculator.invoke({"expression": "1 / 0"}).startswith("error:")


def test_page_text_strips_markup_and_truncates() -> None:
    html = "<html><style>p{}</style><script>x()</script><p>Hello   <b>world</b></p></html>"
    assert PageText.from_html(html) == "Hello world"
    assert PageText.from_html(html, limit=5) == "Hello"


def test_page_text_unescapes_entities() -> None:
    assert PageText.from_html("lover&#039;s <i>phone</i> &amp; more") == "lover's phone & more"
