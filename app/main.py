"""
Deadline Rescue Squad — FastAPI entry point.
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db.database import init_db
from app.api import users, sync, tasks, workflow, plans, auth

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — initialising database …")
    init_db()
    os.makedirs(settings.TOKEN_STORAGE_DIR, exist_ok=True)
    logger.info("Startup complete.")
    yield
    logger.info("Shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Multi-agent productivity assistant that analyses your tasks, calendar, "
        "Gmail and notes to generate a personalised deadline rescue plan."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router,     prefix="/auth",     tags=["Auth"])
app.include_router(users.router,    prefix="/users",    tags=["Users"])
app.include_router(sync.router,     prefix="/sync",     tags=["Sync"])
app.include_router(tasks.router,    prefix="/tasks",    tags=["Tasks"])
app.include_router(workflow.router, prefix="/workflow", tags=["Workflow"])
app.include_router(plans.router,    prefix="/plans",    tags=["Plans"])

# ── Static UI ─────────────────────────────────────────────────────────────────
import pathlib as _pathlib
_static_dir = _pathlib.Path(__file__).parent / "static"
if _static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(str(_static_dir / "index.html"))


if settings.ENABLE_DEBUG_ENDPOINTS:
    @app.get("/debug/llm", tags=["Health"])
    async def debug_llm():
        """Temporary debug — tests Gemini directly from server context."""
        from app.config import get_settings
        cfg = get_settings()
        key_set = bool(cfg.GOOGLE_API_KEY)
        model_name = cfg.GEMINI_MODEL
        try:
            from app.services.llm_service import chat
            result = chat("You are helpful.", "Reply with just the word: working", expect_json=False)
            return {"key_set": key_set, "model": model_name, "llm_status": "ok", "response": result}
        except Exception as e:
            return {"key_set": key_set, "model": model_name, "llm_status": "error", "error": str(e)}


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=settings.DEBUG)
