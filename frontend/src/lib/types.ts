export type JobStatus =
  | "queued"
  | "processing"
  | "awaiting_review"
  | "completed"
  | "failed"
  | "cancelled";

export type Job = {
  id: string;
  document_id: string;
  status: JobStatus;
  current_node?: string | null;
  progress_pct: number;
  doc_type?: string | null;
  classifier_confidence?: number | null;
  error?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  trace_id?: string | null;
  observability?: Record<string, unknown> | null;
  requires_human_review?: boolean;
  human_review_reason?: string | null;
};

export type JobList = {
  items: Job[];
  page: number;
  page_size: number;
  total: number;
};

export type OperationalMetrics = {
  generated_at: string;
  jobs_by_status: Record<string, number>;
  active_jobs: number;
  review_backlog: number;
  failed_jobs: number;
};

export type Finding = {
  field?: string | null;
  severity?: "info" | "warning" | "error" | string;
  message?: string | null;
  rule?: string | null;
};

export type JobResult = {
  job_id: string;
  document_id: string;
  doc_type: string;
  schema_version: string;
  payload: Record<string, unknown>;
  findings: Finding[];
  overall_confidence: number;
  auto_approved: boolean;
  finalized_by: string;
  finalized_at?: string | null;
};

export type DatasetSummary = {
  documents?: number;
  documents_scanned?: number;
  classification_accuracy?: number;
  extractable_documents?: number;
  avg_overall_confidence?: number;
  expected_types?: Record<string, number>;
  predicted_types?: Record<string, number>;
  doc_type_counts?: Record<string, number>;
  field_counts?: Record<string, number>;
  route_counts?: Record<string, number>;
  total_errors?: number;
  total_warnings?: number;
  mcp_tool_calls?: number;
};

export type InvoiceFieldType = "text" | "number" | "date" | "currency";

export type InvoiceField = {
  key: string;
  label: string;
  type: InvoiceFieldType;
  required?: boolean;
  order: number;
};

export type UploadedFile = {
  /** Stable local id (not the server's document id). */
  localId: string;
  file: File;
  /** 0..100. */
  uploadProgress: number;
  /** Filled after upload succeeds. */
  documentId?: string;
  jobId?: string;
  statusUrl?: string;
  /** Last known Job snapshot from the polling loop. */
  job?: Job;
  /** Cached result if the user already opened the review form. */
  result?: JobResult;
  /** Stage label ("uploading", "queued", "classifying", ...). */
  stage: string;
  /** Error message if upload or polling failed. */
  error?: string | null;
  /** Set once the user has acted on the result. */
  reviewed?: boolean;
};

export type ToastTone = "info" | "success" | "warning" | "danger";

export type ToastMessage = {
  id: string;
  tone: ToastTone;
  title: string;
  description?: string;
  /** Auto-dismiss after this many ms; 0 means manual dismiss only. */
  durationMs?: number;
};
