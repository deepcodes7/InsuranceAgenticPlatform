"""
FastAPI application entry point.

Run with:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.services.fraud_service import fraud_service
from app.services.severity_service import severity_service

# Routers
from app.api.v1.endpoints import admin, chat, health, predict, severity

setup_logging()
logger = get_logger(__name__)


# ------------------------------------------------------------------
# Lifespan (replaces deprecated on_event)
# ------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: load model artifacts.  Shutdown: log stats."""
    logger.info("Starting %s ...", settings.APP_NAME)
    fraud_service.load_model()
    severity_service.load_model()
    logger.info("API is ready to accept requests!")
    logger.info("  Swagger UI : http://%s:%s/docs", settings.HOST, settings.PORT)
    logger.info("  ReDoc       : http://%s:%s/redoc", settings.HOST, settings.PORT)
    yield
    logger.info(
        "Shutting down ... served %d fraud predictions, %d severity predictions",
        fraud_service.prediction_count,
        severity_service.prediction_count,
    )


# ------------------------------------------------------------------
# App factory
# ------------------------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    description="""
    Real-time insurance fraud prediction using XGBoost.

    ## Features
    * Real-time fraud scoring for individual claims
    * Batch processing for multiple claims
    * Multi-tier risk assessment (high / medium / low)
    * Detailed recommendations for investigators
    * LLM-powered conversational claim intake (coming soon)
    """,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    contact={"name": "Deep - AI Team", "email": "deep@example.com"},
    license_info={"name": "Internal Use Only"},
)


# ------------------------------------------------------------------
# Mount routers
# ------------------------------------------------------------------

app.include_router(health.router)
app.include_router(predict.router, prefix="/api/v1")
app.include_router(severity.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")

# Web UI: static assets and home page
_WEB_DIR = Path(__file__).resolve().parent / "web"
_STATIC_DIR = _WEB_DIR / "static"
_TEMPLATES_DIR = _WEB_DIR / "templates"

app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.get("/app", response_class=FileResponse)
async def serve_web_app():
    """Serve the web UI (tabs: Home, Configuration, Monitoring, Admin)."""
    return FileResponse(_TEMPLATES_DIR / "index.html")

