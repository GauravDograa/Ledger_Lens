"use client";

import { BarChart3, CheckCircle2, Database, FileSearch } from "lucide-react";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Card } from "@/components/ui/Card";
import { MetricCard } from "@/components/ui/MetricCard";
import type { DatasetSummary } from "@/lib/types";

function pct(value?: number) {
  return typeof value === "number" ? `${Math.round(value * 100)}%` : "--";
}

function totalDocs(summary?: DatasetSummary | null) {
  return summary?.documents ?? summary?.documents_scanned ?? "--";
}

function TypeTable({ title, values }: Readonly<{ title: string; values?: Record<string, number> }>) {
  return (
    <Card>
      <h3 className="font-semibold text-slate-950">{title}</h3>
      <div className="mt-4 space-y-2">
        {Object.entries(values ?? {}).map(([key, count]) => (
          <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm" key={key}>
            <span className="font-medium text-slate-700">{key.replaceAll("_", " ")}</span>
            <span className="font-semibold text-slate-950">{count}</span>
          </div>
        ))}
      </div>
    </Card>
  );
}

export default function BenchmarksPage() {
  const [indian, setIndian] = useState<DatasetSummary | null>(null);
  const [fatura, setFatura] = useState<DatasetSummary | null>(null);

  useEffect(() => {
    Promise.all([
      fetch("/evaluation/indian_electronics/summary.json").then((r) => r.json()),
      fetch("/evaluation/fatura/summary.json").then((r) => r.json())
    ]).then(([indianSummary, faturaSummary]) => {
      setIndian(indianSummary);
      setFatura(faturaSummary);
    });
  }, []);

  return (
    <AppShell requiredRoles={["admin"]}>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Indian retail PDFs" value={totalDocs(indian)} helper="Synthetic electronics-store dataset" tone="emerald" />
        <MetricCard label="Classification" value={pct(indian?.classification_accuracy)} helper="Matched expected document types" tone="emerald" />
        <MetricCard label="Extractable" value={indian?.extractable_documents ?? "--"} helper="Documents with structured output" />
        <MetricCard label="FATURA scanned" value={totalDocs(fatura)} helper="Large benchmark pass" />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1fr_420px]">
        <Card>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-slate-950">Indian electronics invoice benchmark</h2>
              <p className="mt-1 text-sm leading-6 text-slate-500">
                Retail electronics PDFs across GST invoices, tax invoices, purchase orders, receipts, challans, bank statements, insurance documents, and medical bills.
              </p>
            </div>
            <FileSearch className="shrink-0 text-slate-400" size={22} />
          </div>
          <div className="mt-5 grid gap-3 md:grid-cols-3">
            <div className="rounded-xl bg-emerald-50 p-4 text-emerald-800">
              <CheckCircle2 size={20} />
              <div className="mt-3 text-2xl font-semibold">{indian?.total_errors ?? 0}</div>
              <div className="text-sm">validation errors</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-4 text-slate-800">
              <Database size={20} />
              <div className="mt-3 text-2xl font-semibold">{indian?.mcp_tool_calls ?? "--"}</div>
              <div className="text-sm">MCP validation calls</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-4 text-slate-800">
              <BarChart3 size={20} />
              <div className="mt-3 text-2xl font-semibold">{pct(indian?.avg_overall_confidence)}</div>
              <div className="text-sm">average confidence</div>
            </div>
          </div>
        </Card>

        <TypeTable title="Document classes detected" values={indian?.predicted_types ?? indian?.expected_types} />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <TypeTable title="FATURA extracted field coverage" values={fatura?.field_counts} />
        <TypeTable title="Agent route counts" values={indian?.route_counts ?? fatura?.route_counts} />
      </div>
    </AppShell>
  );
}
