# Golden Minutes

A multilingual (English, Hindi, Hinglish) **voice agent that helps victims of online financial fraud in India
note down the details of what happened**, calmly and in a fixed order, so they can report quickly. It produces a
structured report for a case handler. It is an independent prototype: **not the police, a bank, or the official
1930 helpline**, and the PDF it produces is not a complaint.

Why it exists: after a fraud, the first minutes matter. Callers are stressed, forget details, and can be
asked the same questions repeatedly. This agent collects the details by voice, never asks for OTPs or PINs,
and answers common "what should I do?" questions from curated official guidance, then hands over.

## How it works

```mermaid
flowchart LR
  V[Caller voice] --> STT[Gnani STT]
  STT --> R{Router}
  R -- answer to the form question --> C[Collect: code-controlled form logic + LLM extractor]
  R -- process question --> G[Guidance: retrieve from Qdrant, grounded LLM answer]
  C --> S[(Session state - LangGraph checkpointer)]
  G --> S
  S --> TTS[Gnani TTS]
  C --> W[Review, confirm, consent, PDF]
  W --> H[Case handler console]
  H <--> M[MCP server]
  G <--> M
```

| Piece | What it does | Where |
|---|---|---|
| **Form logic in code** | Code decides what to ask next and validates every value; the LLM only reads messy speech into fields. Short answers are parsed without any model call. | `app/services/conversation.py`, `parsers.py` |
| **Agent (LangGraph)** | A graph routes each turn to *collect* or *guidance*, with per-session state kept by a checkpointer, so the client only sends the new transcript. | `app/agent/` |
| **Vector DB (Qdrant)** | Curated guidance (1930, cybercrime.gov.in, RBI liability rules, first steps) is embedded and retrieved. Answers cite sources; below a similarity threshold the agent says it is not sure and points to 1930. | `app/retrieval/`, `app/knowledge/` |
| **MCP server** | Exposes guidance search and the handler's report queue (list, read, change status) to any MCP client. | `mcp_server/server.py` |
| **Safety & privacy** | Secret redaction (OTP, PIN, CVV, Luhn-checked card numbers), prompt-injection guard, explicit confirm then consent before saving, token-protected drafts, **no caller speech in logs by default**. | `llm.py`, `report_workflow.py`, `core/telemetry.py` |
| **LLMOps** | Offline quality gates in CI, scheduled live eval, per-path latency percentiles at `/api/agent/stats`. | `evals/`, `.github/workflows/` |

## Run it

```bash
cp .env.example .env        # add GROQ_API_KEY, ADMIN_API_TOKEN, and your Gnani settings
docker compose up --build   # API on :8000, Qdrant on :6333
```

Without Docker:

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
python -m unittest discover -s tests -t .      # or: python -m pytest
python -m uvicorn main:app --reload --port 8000
```

New endpoints (existing `/api/conversation/turn` is unchanged):

* `POST /api/agent/session` returns `{session_id, opening, current_field}`
* `POST /api/agent/turn` with `{session_id, transcript, language}` returns the same fields as the old turn endpoint, plus `route`, `path`, `sources`
* `GET /api/agent/stats` (admin token) returns latency p50/p95 per path

## Evaluation

Run any of these yourself; none of the numbers below are marketing, and each states how it was measured.

| Eval | Command | Needs | Result |
|---|---|---|---|
| Router: answer vs process question | `python -m evals.eval_routing` | nothing | 33/33 on 33 cases I wrote. The first draft of the router got 5 of 9 unseen phrases right; the failures were fixed and added as regression cases. |
| Retrieval | `python -m evals.eval_retrieval` | nothing | Recall@3 95% (19/20) with the offline hashing embedder on 20 questions I wrote. Re-run with `EMBEDDER=fastembed` to compare. |
| Extraction (live) | `python -m evals.eval_extraction` | `GROQ_API_KEY` | **Not run yet in this repo.** 8 scenarios (6 original, 2 mid-conversation corrections). |
| Unit and API tests | `python -m pytest` | nothing | 71 tests |

**Limits you should know about:** the routing and retrieval sets were written by the same person who wrote the
code, so they are regression tests, not a measure of real-world accuracy. Replace them with questions from real
users. The extraction set is small (8 scenarios); expand it before quoting a headline number.

## Safety and privacy decisions

* The agent never asks for, stores, or repeats an OTP, PIN, CVV, password, or card number. They are redacted
  before reaching the model, the logs, or the report.
* Nothing is saved without an explicit confirmation step, then a separate consent step. Authorization flags
  come from server-side state, not from the request.
* Caller speech is not written to logs unless `LOG_CONTENT=1` (debugging only).
* Guidance answers use only retrieved passages and never promise recovery. Each passage carries its source URL
  and review date. **Re-verify the knowledge files before any real use**; rules change.

## Limitations and roadmap

* Session state is in memory (single instance). Next: a persistent checkpointer (Postgres or SQLite).
* Reports are stored as files; a real deployment needs a database, retention limits, and encryption at rest.
* Dense retrieval only. Next: hybrid (keyword + vector) search and a reranker, judged by recall@k.
* Routing is rule-based and will miss phrasings; next: a small LLM fallback classifier measured against the same cases.
* Bank-name matching is still a 25-entry dictionary; next: fuzzy/vector matching for spoken variants.
* Barge-in (interrupting the assistant mid-sentence) lives in the frontend; wire turn cancellation to `/api/agent/turn`.
