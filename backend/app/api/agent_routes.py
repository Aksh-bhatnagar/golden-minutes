from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException

from app.api.routes import ConversationTurnRequest
from app.core.admin_auth import require_admin
from app.core.telemetry import STATS, preview
from app.core.timing import log
from app.services.conversation import build_report_summary

router = APIRouter(prefix="/api/agent", tags=["Agent"])


def get_graph():  # indirection so tests can replace it
    from app.agent.graph import get_graph as _get

    return _get()


@router.post("/turn")
async def agent_turn(payload: ConversationTurnRequest):
    started = perf_counter()
    try:
        state = await get_graph().ainvoke({
            "transcript": payload.transcript,
            "language": payload.language,
            "report": payload.report.model_dump(),
            "current_field": payload.current_field,
            "history": [item.model_dump() for item in payload.conversation_history],
        })
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        log("AGENT", f"failed: {exc}")
        raise HTTPException(
            status_code=502,
            detail="The conversation service is temporarily unavailable.",
        ) from exc

    elapsed = perf_counter() - started
    STATS.record(state.get("path"), elapsed)
    log(
        "AGENT",
        f"total={elapsed:.2f}s route={state.get('route')} path={state.get('path')} "
        f"lang={payload.language} in={preview(payload.transcript, 50)}",
    )

    report = state["report"]
    summary = state.get("summary")
    if summary is None:  # guidance turns do not change the report
        summary = build_report_summary(payload.report)

    return {
        "report": report,
        "response": state["response"],
        "action": state["action"],
        "current_field": state.get("current_field"),
        "needs_review": state.get("needs_review", False),
        "review_fields": state.get("review_fields", []),
        "summary": summary,
        "model": state.get("model"),
        "language": state.get("language", payload.language),
        "route": state.get("route"),
        "path": state.get("path"),
        "sources": state.get("sources", []),
    }


@router.get("/stats", dependencies=[Depends(require_admin)])
def stats():
    """Turn latency percentiles by processing path (no caller content)."""
    return STATS.summary()
