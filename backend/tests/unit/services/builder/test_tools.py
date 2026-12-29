from typing import Any

import pytest
from ddgs.exceptions import DDGSException

from app.services.builder import tools
from app.services.builder.tools import PageText, SafeCalculator, calculator, fetch_url, web_search


class FakeSearch:
    """Fails the given number of times, then answers."""

    def __init__(self, failures: int) -> None:
        self.failures = failures

    def __call__(self, **_: Any) -> "FakeSearch":
        return self

    def text(self, query: str, **_: Any) -> list[dict[str, str]]:
        if self.failures:
            self.failures -= 1
            raise DDGSException("engine blocked")
        return [{"title": query, "href": "https://a.example", "body": "snippet"}]


async def test_web_search_retries_a_blocked_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tools, "DDGS", FakeSearch(failures=1))
    assert await web_search.ainvoke({"query": "tea"}) == "tea\nhttps://a.example\nsnippet"


async def test_web_search_reports_failure_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tools, "DDGS", FakeSearch(failures=9))
    assert await web_search.ainvoke({"query": "tea"}) == "error: engine blocked"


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


@pytest.mark.parametrize(
    "expression",
    ["9 ** 9 ** 9", "(-9) ** 99999999", "2.0 ** 99999", "(-1) ** 0.5 % 2", "+".join(["1"] * 5000)],
)
def test_calculator_refuses_what_it_cannot_work_out(expression: str) -> None:
    assert calculator.invoke({"expression": expression}).startswith("error:")


def test_calculator_still_handles_large_powers() -> None:
    assert calculator.invoke({"expression": "2 ** 1000"}) == str(2**1000)


@pytest.mark.parametrize(
    "url", ["http://127.0.0.1:8543/api/v1/agents", "http://[::1]/", "file:///etc/passwd", "http://["]
)
async def test_fetch_url_reports_addresses_it_will_not_open(url: str) -> None:
    assert (await fetch_url.ainvoke({"url": url})).startswith("error:")


def test_page_text_strips_markup_and_truncates() -> None:
    html = "<html><style>p{}</style><script>x()</script><p>Hello   <b>world</b></p></html>"
    assert PageText.from_html(html) == "Hello world"
    assert PageText.from_html(html, limit=5) == "Hello"


def test_page_text_unescapes_entities() -> None:
    assert PageText.from_html("lover&#039;s <i>phone</i> &amp; more") == "lover's phone & more"
