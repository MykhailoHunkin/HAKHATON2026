from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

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
@app.middleware("http")
async def require_login(request: Request, call_next):
    public_paths = {"/", "/auth/login", "/auth/register", "/auth/logout", "/favicon.ico"}
    is_public = (
        request.url.path in public_paths
        or request.url.path.startswith("/static/")
        or request.url.path.startswith("/api/")
        or request.url.path in {"/docs", "/redoc", "/openapi.json"}
    )
    if get_settings().app_env != "test" and not is_public and not request.session.get("user_id"):
        return RedirectResponse(url="/", status_code=303)
    if get_settings().app_env != "test" and request.session.get("user_id"):
        role = request.session.get("role")
        if request.url.path.startswith("/teach") and role != "teacher":
            return RedirectResponse(url=f"/learn/{request.session['user_id']}", status_code=303)
        if request.url.path.startswith("/learn") and role != "student":
            return RedirectResponse(url="/teach", status_code=303)
    return await call_next(request)


# Added after the function middleware so it wraps it and initializes request.session first.
app.add_middleware(SessionMiddleware, secret_key=get_settings().session_secret, same_site="lax")

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

app.include_router(api.router, prefix="/api", tags=["api"])
app.include_router(tukey.router)
app.include_router(ui.router)
