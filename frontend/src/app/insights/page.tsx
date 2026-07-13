"use client";

import { Download, FileJson, Printer } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { MetricCard } from "@/components/ui/MetricCard";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { getJobResult, listJobs } from "@/lib/api";
import { aggregateJobs } from "@/lib/jobs/aggregate";
import { exportCsv, exportJson } from "@/lib/jobs/csv";
import { openPrintableHtml } from "@/lib/jobs/printable";
import type { Job, JobResult } from "@/lib/types";

export default function InsightsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [results, setResults] = useState<JobResult[]>([]);
  const [loading, setLoading] = useState(true);
  const aggregates = useMemo(() => aggregateJobs(results), [results]);

  useEffect(() => {
    void listJobs({ pageSize: 100 })
      .then(async (response) => {
        setJobs(response.items);
        const settled = await Promise.allSettled(response.items.map((job) => getJobResult(job.id)));
        setResults(settled.flatMap((item) => (item.status === "fulfilled" ? [item.value] : [])));
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Loaded jobs" value={jobs.length} helper="From /jobs" />
        <MetricCard label="Exportable results" value={results.length} helper="Results available now" tone="emerald" />
        <MetricCard label="Line rows" value={aggregates.lineItemRows} helper="CSV row estimate" />
        <MetricCard label="Avg confidence" value={`${Math.round(aggregates.avgConfidence * 100)}%`} helper="Across loaded results" />
      </div>

      <Card className="mt-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-950">Export center</h2>
            <p className="text-sm text-slate-500">Download structured output for finance, audit, or interview demos.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button disabled={!results.length} onClick={() => exportCsv(results)} variant="secondary">
              <Download size={16} />
              CSV
            </Button>
            <Button disabled={!results.length} onClick={() => exportJson(results)} variant="secondary">
              <FileJson size={16} />
              JSON
            </Button>
            <Button disabled={!results.length} onClick={() => openPrintableHtml(results)}>
              <Printer size={16} />
              Print
            </Button>
          </div>
        </div>
      </Card>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1fr_360px]">
        <Card>
          <h2 className="text-lg font-semibold text-slate-950">Job table</h2>
          <div className="mt-4 overflow-x-auto thin-scrollbar">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr><th className="py-3">Job</th><th>Type</th><th>Status</th><th>Confidence</th><th>Document</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {jobs.map((job) => {
                  const result = results.find((item) => item.job_id === job.id);
                  return (
                    <tr key={job.id}>
                      <td className="py-3 font-mono text-xs font-semibold">{job.id}</td>
                      <td>{result?.doc_type ?? job.doc_type ?? "-"}</td>
                      <td><StatusBadge status={job.status} /></td>
                      <td>{result ? `${Math.round(result.overall_confidence * 100)}%` : "-"}</td>
                      <td>{job.document_id}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!jobs.length && !loading ? <EmptyState className="mt-4" title="No jobs loaded" description="Upload or process documents first." /> : null}
        </Card>

        <Card>
          <h2 className="font-semibold text-slate-950">Type breakdown</h2>
          <div className="mt-4 space-y-2">
            {Object.entries(aggregates.byType).map(([type, count]) => (
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm" key={type}>
                <span className="font-medium text-slate-700">{type.replaceAll("_", " ")}</span>
                <span className="font-semibold text-slate-950">{count}</span>
              </div>
            ))}
          </div>
          {!Object.keys(aggregates.byType).length ? <p className="mt-3 text-sm text-slate-500">No result payloads available yet.</p> : null}
        </Card>
      </div>
    </AppShell>
  );
}
