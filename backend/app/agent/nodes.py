"""Graph nodes as plain async functions over a state dict.

They know nothing about LangGraph or pydantic, so they are unit-testable with fakes.
graph.py wires them into a LangGraph StateGraph.
"""
from typing import Any, Awaitable, Callable, TypedDict

from app.agent.router import classify_turn
from app.services.questions import QUESTION_TEXT, TEMPLATE_LANGS

MAX_HISTORY = 10


class TurnState(TypedDict, total=False):
    # input for one turn
    transcript: str
    language: str
    # persisted across turns (per session, by the checkpointer)
    report: dict[str, Any]
    current_field: str | None
    history: list[dict[str, str]]
    summary: dict[str, Any]
    # output of one turn
    route: str
    response: str
    action: str
    needs_review: bool
    review_fields: list[str]
    model: str | None
    path: str | None
    sources: list[dict[str, Any]]


class Nodes:
    def __init__(self, route, collect, guidance, pick_branch):
        self.route = route
        self.collect = collect
        self.guidance = guidance
        self.pick_branch = pick_branch


def _reask(field: str | None, language: str) -> str:
    if not field or field not in QUESTION_TEXT:
        return ""
    lang = language if language in TEMPLATE_LANGS else "en"
    return QUESTION_TEXT[field][lang][0]


def _append(history: list[dict[str, str]] | None, user: str, assistant: str):
    out = list(history or []) + [
        {"role": "user", "content": user},
        {"role": "assistant", "content": assistant},
    ]
    return out[-MAX_HISTORY:]


def make_nodes(
    *,
    collect: Callable[..., Awaitable[dict[str, Any]]],
    guidance: Callable[..., Awaitable[Any]],
    is_sensitive: Callable[[str], bool],
    redact: Callable[[str], str],
) -> Nodes:
    async def route_node(state: TurnState) -> dict[str, Any]:
        text = state["transcript"]
        if is_sensitive(text):  # a leaked secret is always handled by the collect path
            return {"route": "collect"}
        asked = state["current_field"] if "current_field" in state else "fraud_type"
        return {"route": classify_turn(text, asked, state.get("language", "en"))}

    async def collect_node(state: TurnState) -> dict[str, Any]:
        language = state.get("language", "en")
        field = state["current_field"] if "current_field" in state else "fraud_type"
        history = state.get("history") or []

        result = await collect(
            report=state.get("report") or {},
            transcript=state["transcript"],
            current_field=field,
            language=language,
            history=history,
        )
        return {
            "report": result["report"],
            "current_field": result["current_field"],
            "history": _append(history, result.get("transcript", ""), result["response"]),
            "summary": result["summary"],
            "response": result["response"],
            "action": result["action"],
            "needs_review": result["needs_review"],
            "review_fields": result["review_fields"],
            "model": result.get("model"),
            "path": result.get("path"),
            "language": result.get("language", language),
            "sources": [],
        }

    async def guidance_node(state: TurnState) -> dict[str, Any]:
        language = state.get("language", "en")
        field = state["current_field"] if "current_field" in state else "fraud_type"
        question = redact(state["transcript"])

        answer = await guidance(question=question, language=language)
        response = f"{answer.text} {_reask(field, language)}".strip()

        return {
            "history": _append(state.get("history"), question, response),
            "response": response,
            "action": "ask",
            "needs_review": False,
            "review_fields": [],
            "model": None,
            "path": "guidance" if answer.grounded else "guidance_fallback",
            "sources": answer.sources,
        }

    def pick_branch(state: TurnState) -> str:
        return state["route"]

    return Nodes(route_node, collect_node, guidance_node, pick_branch)
