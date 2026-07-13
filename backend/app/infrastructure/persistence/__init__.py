"""Persistence (Postgres/SQLAlchemy/Alembic)."""

from .database import get_engine, get_session_factory, dispose
from .models import (
    Base,
    DocumentORM,
    JobORM,
    ExtractionResultORM,
    ValidationFindingORM,
    AuditLogORM,
)
from .repositories import (
    DocumentRepositoryImpl,
    JobRepositoryImpl,
    ExtractionResultRepositoryImpl,
    ValidationFindingRepositoryImpl,
    AuditRepositoryImpl,
)
from .uow import SqlAlchemyUnitOfWork, uow_scope

__all__ = [
    "get_engine",
    "get_session_factory",
    "dispose",
    "Base",
    "DocumentORM",
    "JobORM",
    "ExtractionResultORM",
    "ValidationFindingORM",
    "AuditLogORM",
    "DocumentRepositoryImpl",
    "JobRepositoryImpl",
    "ExtractionResultRepositoryImpl",
    "ValidationFindingRepositoryImpl",
    "AuditRepositoryImpl",
    "SqlAlchemyUnitOfWork",
    "uow_scope",
]
