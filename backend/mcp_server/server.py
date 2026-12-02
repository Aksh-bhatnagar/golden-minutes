"""Golden Minutes MCP server: lets any MCP client (Claude Desktop, an agent, an IDE)
search the guidance knowledge base and work the case handler's report queue.

Run from the backend folder:
    python -m mcp_server.server                       # stdio, for local clients
    MCP_TRANSPORT=streamable-http python -m mcp_server.server

The report tools expose personal data. Run it only where the handler console would be
trusted, and put authentication in front of the HTTP transport.
"""
import os
from typing import Literal

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP

from app.api.admin_routes import StatusUpdate
from app.api.admin_routes import list_reports as _list_reports
from app.api.admin_routes import set_status as _set_status
from app.retrieval.service import get_retriever
from app.services.report_storage import REFERENCE_PATTERN, REPORTS_DIR

mcp = FastMCP("golden-minutes")

Status = Literal["new", "in_progress", "resolved"]


def _summary(item: dict) -> dict:
    report = item.get("report", {})
    return {
        "reference": item.get("reference"),
        "created_at": item.get("created_at"),
        "status": item.get("status", "new"),
        "priority": item.get("priority"),
        "amount_inr": report.get("amount_inr"),
        "bank_or_payment_app": report.get("bank_or_payment_app"),
        "fraud_type": report.get("fraud_type"),
    }


@mcp.tool()
def search_guidance(query: str, category: str | None = None, k: int = 3) -> list[dict]:
    """Search the curated fraud-reporting guidance (1930, cybercrime.gov.in, RBI rules,
    first steps). Returns passages with their official source and review date."""
    hits = get_retriever().search(query, k=max(1, min(k, 5)), category=category)
    return [
        {
            "title": h.chunk.title,
            "text": h.chunk.text,
            "category": h.chunk.category,
            "source": h.chunk.source,
            "reviewed": h.chunk.reviewed,
            "score": round(h.score, 3),
        }
        for h in hits
    ]


@mcp.tool()
def list_reports(status: Status | None = None, priority: str | None = None) -> list[dict]:
    """List saved fraud reports, newest first. Filter by status or priority
    (high, medium, low). Priority is derived from the amount lost."""
    items = _list_reports()
    if status:
        items = [i for i in items if i.get("status", "new") == status]
    if priority:
        items = [i for i in items if i.get("priority") == priority]
    return [_summary(i) for i in items]


@mcp.tool()
def get_report(reference: str) -> dict:
    """Return one report in display form, by reference such as G15-1A2B3C4D."""
    if not REFERENCE_PATTERN.fullmatch(reference):
        return {"error": "Invalid report reference."}
    for item in _list_reports():
        if item.get("reference") == reference:
            return {
                "reference": reference,
                "status": item.get("status", "new"),
                "priority": item.get("priority"),
                "created_at": item.get("created_at"),
                "details": item.get("display", {}),
            }
    return {"error": "Report not found."}


@mcp.tool()
def set_report_status(reference: str, status: Status) -> dict:
    """Move a report between new, in_progress and resolved."""
    try:
        return _set_status(reference, StatusUpdate(status=status))
    except HTTPException as exc:
        return {"error": exc.detail}


if __name__ == "__main__":
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
