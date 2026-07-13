"""FastAPI application factory + lifespan."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.settings import get_settings
from app.security import require_auth
from app.presentation.error_handlers import register_exception_handlers
from app.presentation.routers import auth, documents, jobs, review, health, ops

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    logging.basicConfig(
        level=s.log_level,
        format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    )
    logger.info("startup env=%s api=%s", s.env, s.api_prefix)
    # Eager-init the LLM + storage singletons; this surfaces config errors early.
    from app.di import get_llm, get_storage, get_queue, get_progress, get_uow_factory

    _ = (get_llm(), get_storage(), get_queue(), get_progress(), get_uow_factory())
    yield
    from app.infrastructure.persistence import dispose

    await dispose()
    logger.info("shutdown complete")


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(
        title="LedgerLens AI Document Intelligence API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.allowed_origins or ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=False,
    )
    register_exception_handlers(app)
    protected = [Depends(require_auth)]
    app.include_router(health.router, prefix=s.api_prefix)
    app.include_router(auth.router, prefix=s.api_prefix)
    app.include_router(documents.router, prefix=s.api_prefix, dependencies=protected)
    app.include_router(jobs.router, prefix=s.api_prefix, dependencies=protected)
    app.include_router(review.router, prefix=s.api_prefix, dependencies=protected)
    app.include_router(ops.router, prefix=s.api_prefix, dependencies=protected)
    return app


app = create_app()


