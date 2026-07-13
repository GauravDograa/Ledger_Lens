import type { JobResult } from "@/lib/types";

export type JobAggregates = {
  total: number;
  autoApproved: number;
  avgConfidence: number;
  byType: Record<string, number>;
  lineItemRows: number;
};

export function aggregateJobs(jobs: JobResult[]): JobAggregates {
  const byType: Record<string, number> = {};
  let confidence = 0;
  let lineItemRows = 0;
  let autoApproved = 0;

  for (const job of jobs) {
    byType[job.doc_type] = (byType[job.doc_type] ?? 0) + 1;
    confidence += job.overall_confidence || 0;
    if (job.auto_approved) autoApproved += 1;
    const items = Array.isArray(job.payload.line_items) ? job.payload.line_items : [];
    lineItemRows += Math.max(1, items.length);
  }

  return {
    total: jobs.length,
    autoApproved,
    avgConfidence: jobs.length ? confidence / jobs.length : 0,
    byType,
    lineItemRows
  };
}
