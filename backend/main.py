from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import APP_NAME, APP_VERSION, CORS_ORIGINS
from app.api.routes import router
from app.api.report_routes import router as report_router
from app.api.admin_routes import router as admin_router
from app.api.agent_routes import router as agent_router

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "An independent multilingual cyber-fraud reporting assistant "
        "prototype. It is not an official helpline or reporting portal."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(report_router)
app.include_router(admin_router)
app.include_router(agent_router)


@app.on_event("startup")
async def warm_up_guidance():
    """Load the embedding model and index the knowledge base before the first call, so the
    first process question is not slow. A failure here must never stop the app."""
    import asyncio

    try:
        from app.retrieval.service import get_retriever

        await asyncio.get_running_loop().run_in_executor(None, get_retriever)
    except Exception as exc:  # guidance falls back to "not sure, call 1930"
        print(f"[startup] guidance retriever unavailable: {type(exc).__name__}: {exc}")


@app.get("/")
def root():
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "message": "Golden Minutes backend is ready",
    }

# Run locally:
# .\venv\Scripts\Activate.ps1  
# python -m uvicorn main:app --reload --port 8000
