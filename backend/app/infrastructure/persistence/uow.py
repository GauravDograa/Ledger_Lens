"""Async Unit-of-Work. Single transaction across all repos."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from app.application.ports.repository import UnitOfWork

from .database import session_scope
from .repositories import (
    AuditRepositoryImpl,
    DocumentRepositoryImpl,
    ExtractionResultRepositoryImpl,
    JobRepositoryImpl,
    ValidationFindingRepositoryImpl,
)

logger = logging.getLogger(__name__)


class SqlAlchemyUnitOfWork:
    def __init__(self) -> None:
        self._cm = None
        self._session = None
        self.documents = None  # type: ignore[assignment]
        self.jobs = None  # type: ignore[assignment]
        self.extractions = None  # type: ignore[assignment]
        self.findings = None  # type: ignore[assignment]
        self.audit = None  # type: ignore[assignment]

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._cm = session_scope()
        self._session = await self._cm.__aenter__()
        self.documents = DocumentRepositoryImpl(self._session)
        self.jobs = JobRepositoryImpl(self._session)
        self.extractions = ExtractionResultRepositoryImpl(self._session)
        self.findings = ValidationFindingRepositoryImpl(self._session)
        self.audit = AuditRepositoryImpl(self._session)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is not None:
                await self._session.rollback()
            else:
                await self._session.commit()
        finally:
            await self._cm.__aexit__(exc_type, exc, tb)
            self._session = None

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()


@asynccontextmanager
async def uow_scope() -> AsyncIterator[SqlAlchemyUnitOfWork]:
    """Convenience entry-point: `async with uow_scope() as u: ...`"""
    uow = SqlAlchemyUnitOfWork()
    async with uow:
        yield uow
