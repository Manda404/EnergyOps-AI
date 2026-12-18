"""FastAPI application bootstrap for EnergyOps-AI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.audio import audio_router
from backend.app.api.routes import router
from backend.app.core.settings import get_settings
from backend.app.observability.langsmith import configure_langsmith, flush_traces
from backend.app.observability.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(settings)
configure_langsmith(settings)
logger = get_logger(component="api")
logger.info("EnergyOps-AI backend starting", environment=settings.app_env)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Flush queued LangSmith traces on shutdown, so the last requests are not lost."""
    yield
    flush_traces()


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Propagate an optional request id header for observability."""
    request_logger = logger.bind(
        method=request.method,
        path=request.url.path,
        request_id=request.headers.get("X-Request-ID", ""),
    )
    request_logger.info("HTTP request started")
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.headers.get("X-Request-ID", "")
    request_logger.info("HTTP request completed", status_code=response.status_code)
    return response


app.include_router(router)
app.include_router(audio_router)
