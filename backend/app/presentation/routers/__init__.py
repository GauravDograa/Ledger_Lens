"""Routers — one per resource."""

from . import auth, documents, jobs, review, health, ops

__all__ = ["auth", "documents", "jobs", "review", "health", "ops"]

