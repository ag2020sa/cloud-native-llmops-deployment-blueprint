from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import audit, auth, chat, evaluation, health, human_review, ingest
from .logging_config import configure_logging
from .settings import get_settings
from .telemetry.metrics import render_prometheus_metrics
from .telemetry.middleware import observability_middleware

settings = get_settings()
configure_logging(settings.log_level)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
UI_DIR = PROJECT_ROOT / "web" / "admin-ui"
ARCHITECTURE_DIR = PROJECT_ROOT / "architecture"

app = FastAPI(
    title="Cloud-Native LLMOps RAG API",
    version=__version__,
    description="FastAPI scaffold for secure Arabic RAG / LLMOps systems.",
)

app.middleware("http")(observability_middleware)


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(render_prometheus_metrics(), media_type="text/plain; version=0.0.4")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/ui/")


app.include_router(health.router, tags=["health"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(ingest.router, prefix="/ingest", tags=["ingest"])
app.include_router(evaluation.router, prefix="/evaluation", tags=["evaluation"])
app.include_router(audit.router, prefix="/audit", tags=["audit"])

# Canonical API contract from the architecture blueprint.
app.include_router(chat.router, prefix="/v1/chat", tags=["v1-chat"])
app.include_router(chat.router, prefix="/v1/rag/query", tags=["v1-rag"])
app.include_router(evaluation.router, prefix="/v1/evals", tags=["v1-evals"])
app.include_router(audit.router, prefix="/v1/audit/events", tags=["v1-audit"])
app.include_router(human_review.router, prefix="/v1/human-review", tags=["v1-human-review"])
app.include_router(ingest.router, prefix="/v1/admin", tags=["v1-admin"])
app.include_router(auth.router, prefix="/v1/auth", tags=["v1-auth"])

if UI_DIR.exists():
    app.mount("/ui", StaticFiles(directory=UI_DIR, html=True), name="admin-ui")

if ARCHITECTURE_DIR.exists():
    app.mount("/architecture-assets", StaticFiles(directory=ARCHITECTURE_DIR), name="architecture-assets")
