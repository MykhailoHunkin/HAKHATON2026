from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.db import init_db
from app.core.log import configure_logging, warn_if_llm_misconfigured
from app.routers import api, tukey, ui


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings)
    warn_if_llm_misconfigured(settings)
    if settings.auto_create_tables:
        init_db()
    yield


app = FastAPI(
    title="AI Tutor",
    version="0.1.0",
    description="Учебный ассистент: подсказки вместо готовых ответов + карточки учеников.",
    lifespan=lifespan,
)

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

app.include_router(api.router, prefix="/api", tags=["api"])
app.include_router(tukey.router)
app.include_router(ui.router)
