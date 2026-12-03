"""Main FastAPI entrypoint serving APIs and the preserved frontend UI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api import (
    admin,
    assistant,
    auth,
    enquiries,
    home_death,
    institution_portal,
    institutions,
)
from backend.app.config import get_settings
from backend.app.database import Base, SessionLocal, engine
from backend.app.seed import seed_database


def init_db_and_seed() -> None:
    """Create tables and ensure seed data exists."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db_and_seed()
    yield


settings = get_settings()
app = FastAPI(
    title="ANGDAAN CONNECT API",
    version="1.0.0",
    description="Unified organ, tissue, and whole-body donation awareness and guidance prototype.",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Include API routers
app.include_router(assistant.router)
app.include_router(institutions.router)
app.include_router(enquiries.router)
app.include_router(home_death.router)
app.include_router(auth.router)
app.include_router(institution_portal.router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "app": settings.app_name, "llm_provider": settings.llm_provider}


# Frontend pages & static assets
frontend_dir = settings.frontend_dir
if (frontend_dir / "images").exists():
    app.mount("/images", StaticFiles(directory=frontend_dir / "images"), name="images")
if (frontend_dir / "js").exists():
    app.mount("/js", StaticFiles(directory=frontend_dir / "js"), name="js")


def _serve_html(filename: str) -> FileResponse:
    path = frontend_dir / filename
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "Page not found."})  # type: ignore[return-value]
    return FileResponse(path, media_type="text/html; charset=utf-8")


@app.get("/", include_in_schema=False)
def serve_home():
    return _serve_html("index.html")


@app.get("/institution", include_in_schema=False)
def serve_institution_portal():
    return _serve_html("institution.html")


@app.get("/admin", include_in_schema=False)
def serve_admin_portal():
    return _serve_html("admin.html")


@app.get("/sources", include_in_schema=False)
def serve_sources_page():
    return _serve_html("sources.html")
