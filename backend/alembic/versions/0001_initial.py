"""Initial schema — 5 tables per Phase 1 plan.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-12
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # documents
    op.create_table(
        "documents",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("object_key", sa.String(512), nullable=False),
        sa.Column("original_filename", sa.String(512), nullable=False),
        sa.Column("mime_type", sa.String(128), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("doc_type", sa.String(64), nullable=True),
        sa.Column("classifier_confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("extra", postgresql.JSONB(), nullable=True),
        sa.UniqueConstraint("sha256", name="uq_documents_sha256"),
    )
    op.create_index("ix_documents_created_at_desc", "documents", [sa.text("created_at DESC")])
    op.create_index("ix_documents_doc_type", "documents", ["doc_type"])

    # jobs
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("document_id", sa.String(64), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("current_node", sa.String(64), nullable=True),
        sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("trace_id", sa.String(64), nullable=True),
        sa.Column("extra", postgresql.JSONB(), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued','running','awaiting_review','completed','failed','cancelled')",
            name="ck_jobs_status",
        ),
    )
    op.create_index("ix_jobs_document_id", "jobs", ["document_id"])
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_created_at_desc", "jobs", [sa.text("created_at DESC")])

    # extraction_results
    op.create_table(
        "extraction_results",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("document_id", sa.String(64), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("schema_version", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("overall_confidence", sa.Float(), nullable=False),
        sa.Column("auto_approved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("finalized_by", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("finalized_by IN ('auto','human')", name="ck_extraction_finalized_by"),
    )
    op.create_index("ix_extraction_results_document_id", "extraction_results", ["document_id"])
    op.create_index("ix_extraction_results_job_id", "extraction_results", ["job_id"])
    op.execute("CREATE INDEX ix_extraction_results_payload_gin ON extraction_results USING gin (payload)")

    # validation_findings
    op.create_table(
        "validation_findings",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "extraction_id",
            sa.String(64),
            sa.ForeignKey("extraction_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rule_id", sa.String(64), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("field", sa.String(128), nullable=True),
        sa.Column("expected", postgresql.JSONB(), nullable=True),
        sa.Column("actual", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("severity IN ('info','warning','error')", name="ck_findings_severity"),
    )
    op.create_index("ix_findings_extraction_id", "validation_findings", ["extraction_id"])
    op.create_index("ix_findings_severity", "validation_findings", ["severity"])

    # audit_log
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("document_id", sa.String(64), nullable=True),
        sa.Column("job_id", sa.String(64), nullable=True),
        sa.Column("actor", sa.String(64), nullable=False),
        sa.Column("event", sa.String(128), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=True),
        sa.Column("trace_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_audit_document_id", "audit_log", ["document_id"])
    op.create_index("ix_audit_job_id", "audit_log", ["job_id"])
    op.create_index("ix_audit_event", "audit_log", ["event"])
    op.create_index("ix_audit_created_at_desc", "audit_log", [sa.text("created_at DESC")])


def downgrade() -> None:
    op.drop_index("ix_audit_created_at_desc", table_name="audit_log")
    op.drop_index("ix_audit_event", table_name="audit_log")
    op.drop_index("ix_audit_job_id", table_name="audit_log")
    op.drop_index("ix_audit_document_id", table_name="audit_log")
    op.drop_table("audit_log")

    op.drop_index("ix_findings_severity", table_name="validation_findings")
    op.drop_index("ix_findings_extraction_id", table_name="validation_findings")
    op.drop_table("validation_findings")

    op.drop_index("ix_extraction_results_payload_gin", table_name="extraction_results")
    op.drop_index("ix_extraction_results_job_id", table_name="extraction_results")
    op.drop_index("ix_extraction_results_document_id", table_name="extraction_results")
    op.drop_table("extraction_results")

    op.drop_index("ix_jobs_created_at_desc", table_name="jobs")
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_index("ix_jobs_document_id", table_name="jobs")
    op.drop_table("jobs")

    op.drop_index("ix_documents_doc_type", table_name="documents")
    op.drop_index("ix_documents_created_at_desc", table_name="documents")
    op.drop_table("documents")
