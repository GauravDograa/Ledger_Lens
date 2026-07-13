"use client";

import { Activity, Bot, Clock, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Card } from "@/components/ui/Card";
import { MetricCard } from "@/components/ui/MetricCard";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { getMetrics, listJobs } from "@/lib/api";
import type { Job, OperationalMetrics } from "@/lib/types";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<OperationalMetrics | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const totalJobs = metrics ? Object.values(metrics.jobs_by_status).reduce((sum, count) => sum + count, 0) : null;

  useEffect(() => {
    Promise.all([getMetrics(), listJobs({ pageSize: 30 })])
      .then(([m, j]) => {
        setMetrics(m);
        setJobs(j.items);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load dashboard"));
  }, []);

  return (
    <AppShell requiredRoles={["admin"]}>
      {error ? <div className="mb-4 rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-700">{error}</div> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Total jobs" value={totalJobs ?? "--"} helper="Documents tracked by the backend" />
        <MetricCard label="Active" value={metrics?.active_jobs ?? "--"} helper="Queued or running graph work" tone="emerald" />
        <MetricCard label="Review backlog" value={metrics?.review_backlog ?? "--"} helper="Waiting for human checkpoint" tone="amber" />
        <MetricCard label="Failed" value={metrics?.failed_jobs ?? "--"} helper="Needs operator attention" tone="rose" />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1fr_360px]">
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-slate-950">Recent document jobs</h2>
              <p className="text-sm text-slate-500">Live status from supervisor and graph execution.</p>
            </div>
            <Activity className="text-slate-400" size={20} />
          </div>
          <div className="mt-5 overflow-x-auto thin-scrollbar">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-3">Job</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Progress</th>
                  <th>Trace</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {jobs.map((job) => (
                  <tr key={job.id}>
                    <td className="py-3 font-medium text-slate-800">{job.id.slice(0, 8)}</td>
                    <td>{job.doc_type ?? "detecting"}</td>
                    <td><StatusBadge status={job.status} /></td>
                    <td>{job.progress_pct}%</td>
                    <td className="font-mono text-xs text-slate-500">{job.trace_id?.slice(0, 12) ?? "--"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <div className="space-y-4">
          {[
            { icon: Bot, title: "Supervisor agent", text: "Chooses OCR, extraction, validation, and review routes dynamically." },
            { icon: ShieldCheck, title: "Validation layer", text: "MCP-style GSTIN, vendor, and ERP checks enrich extraction quality." },
            { icon: Clock, title: "Resume ready", text: "Paused jobs can be resumed after human corrections." }
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Card className="p-4" key={item.title}>
                <div className="flex gap-3">
                  <div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-700">
                    <Icon size={18} />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-950">{item.title}</h3>
                    <p className="mt-1 text-sm leading-5 text-slate-500">{item.text}</p>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      </div>
    </AppShell>
  );
}
