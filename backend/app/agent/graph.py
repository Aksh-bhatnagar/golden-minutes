"""LangGraph wiring: route -> (collect | guidance).

The graph is stateless on purpose. The frontend keeps the report, current question and
history, and rolls them back when the caller keeps talking after a reply was sent, so the
server must not hold conversation state of its own. Each call receives the full state and
returns the updated one."""
from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import TurnState, make_nodes


def build_graph(*, collect, guidance, is_sensitive, redact, checkpointer=None):
    nodes = make_nodes(
        collect=collect, guidance=guidance, is_sensitive=is_sensitive, redact=redact
    )

    graph = StateGraph(TurnState)
    graph.add_node("route", nodes.route)
    graph.add_node("collect", nodes.collect)
    graph.add_node("guidance", nodes.guidance)

    graph.add_edge(START, "route")
    graph.add_conditional_edges(
        "route", nodes.pick_branch, {"collect": "collect", "guidance": "guidance"}
    )
    graph.add_edge("collect", END)
    graph.add_edge("guidance", END)

    return graph.compile(checkpointer=checkpointer)


# ---- production wiring -------------------------------------------------------------

async def _collect(*, report, transcript, current_field, language, history):
    """Adapter: the existing form logic, unchanged, behind a dict-in dict-out interface."""
    from app.models.report import FraudReport
    from app.services.conversation import process_conversation_answer

    result = await process_conversation_answer(
        report=FraudReport.model_validate(report or {}),
        transcript=transcript,
        current_field=current_field,
        language=language,
        conversation_history=history[-4:],
    )
    out = {
        key: result[key]
        for key in ("response", "action", "current_field", "needs_review",
                    "review_fields", "summary", "transcript", "model", "path", "language")
    }
    out["report"] = result["report"].model_dump()
    return out


async def _guidance(*, question, language):
    from app.agent.guidance import FALLBACK, GuidanceAnswer, answer_guidance
    from app.retrieval.service import get_retriever
    from app.services.questions import pick

    try:
        retriever = get_retriever()
    except Exception:  # e.g. Qdrant unreachable: degrade, never break the call
        return GuidanceAnswer(pick(FALLBACK, language), [], False)
    return await answer_guidance(question, language, retriever)


@lru_cache(maxsize=1)
def get_graph():
    from app.services.llm import contains_sensitive_disclosure, redact_sensitive_secrets

    return build_graph(
        collect=_collect,
        guidance=_guidance,
        is_sensitive=contains_sensitive_disclosure,
        redact=redact_sensitive_secrets,
    )
