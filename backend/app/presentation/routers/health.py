"""Health/readiness endpoints."""

from __future__ import annotations

import logging

import httpx
import redis
from fastapi import APIRouter
from sqlalchemy import text

from app.settings import get_settings

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok"}


@router.get("/readyz")
async def readyz() -> dict:
    s = get_settings()
    out: dict = {"status": "ok", "deps": {}}
    # DB
    try:
        from app.infrastructure.persistence import get_engine

        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        out["deps"]["postgres"] = "ok"
    except Exception as e:
        out["status"] = "degraded"
        out["deps"]["postgres"] = f"fail: {e}"
    # Redis
    try:
        r = redis.from_url(s.redis_url)
        r.ping()
        out["deps"]["redis"] = "ok"
    except Exception as e:
        out["status"] = "degraded"
        out["deps"]["redis"] = f"fail: {e}"
    # Ollama
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{s.ollama_base}/api/tags")
            r.raise_for_status()
            out["deps"]["ollama"] = "ok"
    except Exception as e:
        out["status"] = "degraded"
        out["deps"]["ollama"] = f"fail: {e}"
    return out
