import ast
import asyncio
import html
import operator
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
from ddgs import DDGS
from ddgs.exceptions import DDGSException
from langchain_core.tools import tool

from app.infrastructures.web_client import public_client

HTTP_TIMEOUT = 20.0
MAX_PAGE_CHARS = 6000
SEARCH_TIMEOUT = 10
SEARCH_RESULTS = 6
SEARCH_ATTEMPTS = 2
MAX_POWER_BITS = 4096
# wikipedia rejects requests without a descriptive user agent
USER_AGENT = "deepagents-builder/0.1 (local exploration)"

TAGS = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.S | re.I)
SPACES = re.compile(r"\s+")


def bounded_pow(base: float, exponent: float) -> Any:
    if isinstance(base, int) and isinstance(exponent, int) and base.bit_length() * exponent > MAX_POWER_BITS:
        raise ValueError("this power is too large to work out")
    return base**exponent


class SafeCalculator:
    OPERATORS: dict[type, Callable[..., Any]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: bounded_pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def evaluate(self, expression: str) -> float:
        return self._eval(ast.parse(expression, mode="eval").body)

    def _eval(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in self.OPERATORS:
            return self.OPERATORS[type(node.op)](self._eval(node.left), self._eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in self.OPERATORS:
            return self.OPERATORS[type(node.op)](self._eval(node.operand))
        raise ValueError(f"Unsupported expression: {ast.unparse(node)}")


class PageText:
    @staticmethod
    def from_html(markup: str, limit: int = MAX_PAGE_CHARS) -> str:
        return SPACES.sub(" ", html.unescape(TAGS.sub(" ", markup))).strip()[:limit]


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression such as (12.5 * 4) / 3 ** 2."""
    try:
        return str(SafeCalculator().evaluate(expression))
    except (ValueError, SyntaxError, ArithmeticError, TypeError, RecursionError) as exc:
        return f"error: {exc}"


@tool
def current_time() -> str:
    """Return the current date and time in UTC, ISO 8601."""
    return datetime.now(UTC).isoformat(timespec="seconds")


@tool
async def fetch_url(url: str) -> str:
    """Download a web page and return its readable text, truncated."""
    async with public_client() as client:
        try:
            response = await client.get(url, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
        except (httpx.HTTPError, httpx.InvalidURL) as exc:
            return f"error: {exc}"
    return PageText.from_html(response.text)


@tool
async def wikipedia_search(query: str) -> str:
    """Search English Wikipedia and return the top matching titles with short excerpts."""
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        try:
            response = await client.get(
                "https://en.wikipedia.org/w/rest.php/v1/search/page",
                params={"q": query, "limit": 5},
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return f"error: {exc}"
    pages = response.json().get("pages", [])
    return (
        "\n".join(f"{p['title']}: {PageText.from_html(p.get('excerpt') or '', 300)}" for p in pages)
        or "no results"
    )


@tool
async def web_search(query: str) -> str:
    """Search the web and return the top results with title, link and snippet. Read a result in full with fetch_url."""
    error = ""
    # each attempt picks search engines at random and some are blocked on some networks
    for _ in range(SEARCH_ATTEMPTS):
        try:
            search = DDGS(timeout=SEARCH_TIMEOUT).text
            results = await asyncio.to_thread(search, query, max_results=SEARCH_RESULTS)
            return "\n\n".join(f"{r['title']}\n{r['href']}\n{r['body']}" for r in results)
        except DDGSException as exc:
            error = str(exc)
    return f"error: {error}"


BUILTIN_TOOLS = [calculator, current_time, fetch_url, web_search, wikipedia_search]
