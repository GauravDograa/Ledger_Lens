"use client";

import { Plus, Save, Trash2 } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Input } from "@/components/ui/Input";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { Textarea } from "@/components/ui/Textarea";
import { pushToast } from "@/components/ui/ToastProvider";
import { getJobResult, listJobs, submitReview } from "@/lib/api";
import type { Finding, Job, JobResult } from "@/lib/types";

const INVOICE_FIELDS = [
  "invoice_number",
  "invoice_date",
  "seller_name",
  "seller_gstin",
  "seller_address",
  "buyer_name",
  "buyer_gstin",
  "buyer_address",
  "place_of_supply",
  "subtotal",
  "total_discount",
  "total_tax",
  "cgst_total",
  "sgst_total",
  "igst_total",
  "round_off",
  "grand_total",
  "amount_in_words",
  "currency",
  "irn",
  "ack_number",
  "ack_date"
];

function isInvoice(result: JobResult | null) {
  return result?.doc_type === "gst_invoice" || result?.doc_type === "tax_invoice";
}

export default function ReviewPage() {
  const search = useSearchParams();
  const requestedJob = search.get("job");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [activeJob, setActiveJob] = useState(requestedJob ?? "");
  const [result, setResult] = useState<JobResult | null>(null);
  const [payload, setPayload] = useState<Record<string, unknown>>({});
  const [notes, setNotes] = useState("Reviewed by operator.");
  const [message, setMessage] = useState("");

  useEffect(() => {
    void listJobs({ pageSize: 50 })
      .then((response) => {
        setJobs(response.items);
        if (!activeJob && response.items[0]) setActiveJob(response.items[0].id);
      })
      .catch((err) => setMessage(err instanceof Error ? err.message : "Could not load jobs"));
  }, [activeJob]);

  useEffect(() => {
    if (!activeJob) return;
    void getJobResult(activeJob)
      .then((next) => {
        setResult(next);
        setPayload(next.payload);
      })
      .catch((err) => {
        setResult(null);
        setMessage(err instanceof Error ? err.message : "Result not ready");
      });
  }, [activeJob]);

  const lineItems = useMemo(() => {
    const items = payload.line_items;
    return Array.isArray(items) ? (items as Record<string, unknown>[]) : [];
  }, [payload.line_items]);

  function setField(key: string, value: string) {
    setPayload((current) => ({ ...current, [key]: value }));
  }

  function setLine(row: number, key: string, value: string) {
    const next = [...lineItems];
    next[row] = { ...next[row], [key]: value };
    setPayload((current) => ({ ...current, line_items: next }));
  }

  async function submit() {
    if (!activeJob) return;
    await submitReview(activeJob, payload, notes);
    pushToast({ tone: "success", title: "Corrections submitted", description: activeJob, durationMs: 3000 });
  }

  return (
    <AppShell>
      <div className="grid gap-5 xl:grid-cols-[360px_1fr]">
        <Card>
          <h2 className="text-lg font-semibold text-slate-950">Review queue</h2>
          <p className="mt-1 text-sm text-slate-500">Open a terminal job to edit extracted fields.</p>
          <div className="mt-5 space-y-2">
            {jobs.length === 0 ? <EmptyState title="No jobs found" description={message || "Upload documents to populate this list."} /> : null}
            {jobs.map((job) => (
              <button
                className="w-full rounded-xl border border-slate-200 p-3 text-left hover:bg-slate-50 focus-ring"
                key={job.id}
                onClick={() => setActiveJob(job.id)}
                type="button"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-mono text-xs font-semibold text-slate-900">{job.id}</span>
                  <StatusBadge status={job.status} />
                </div>
                <p className="mt-2 text-xs text-slate-500">{job.doc_type ?? "unknown"} · {job.current_node ?? "waiting"}</p>
              </button>
            ))}
          </div>
        </Card>

        <Card>
          {!result ? (
            <EmptyState title="No editable result loaded" description={message || "Select a completed or review-ready job."} />
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-slate-950">{result.doc_type.replaceAll("_", " ")} review</h2>
                  <p className="text-sm text-slate-500">Confidence {Math.round(result.overall_confidence * 100)}% · {result.job_id}</p>
                </div>
                <Button onClick={submit}>
                  <Save size={16} />
                  Submit
                </Button>
              </div>

              <FindingsList findings={result.findings} />

              {isInvoice(result) ? (
                <>
                  <div className="mt-6 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                    {INVOICE_FIELDS.map((field) => (
                      <Input key={field} label={field.replaceAll("_", " ")} onChange={(event) => setField(field, event.target.value)} value={String(payload[field] ?? "")} />
                    ))}
                  </div>
                  <LineItemTable items={lineItems} onAdd={() => setPayload((current) => ({ ...current, line_items: [...lineItems, {}] }))} onRemove={(index) => setPayload((current) => ({ ...current, line_items: lineItems.filter((_, i) => i !== index) }))} onUpdate={setLine} />
                </>
              ) : (
                <GenericKeyValueForm payload={payload} setPayload={setPayload} />
              )}

              <Textarea className="mt-5" label="Review notes" onChange={(event) => setNotes(event.target.value)} value={notes} />
            </>
          )}
        </Card>
      </div>
    </AppShell>
  );
}

function FindingsList({ findings }: Readonly<{ findings: Finding[] }>) {
  if (!findings.length) return null;
  return (
    <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
      <h3 className="text-sm font-semibold text-slate-900">Findings</h3>
      <ul className="mt-2 space-y-1 text-sm text-slate-600">
        {findings.map((finding, index) => (
          <li key={`${finding.field}-${index}`}>{finding.severity ?? "info"} · {finding.field ?? "document"} · {finding.message}</li>
        ))}
      </ul>
    </div>
  );
}

function LineItemTable({ items, onAdd, onRemove, onUpdate }: Readonly<{ items: Record<string, unknown>[]; onAdd: () => void; onRemove: (index: number) => void; onUpdate: (row: number, key: string, value: string) => void }>) {
  const fields = ["sl_no", "description", "hsn_sac", "quantity", "unit_price", "discount", "taxable_value", "cgst_rate", "cgst_amount", "sgst_rate", "sgst_amount", "igst_rate", "igst_amount", "total"];
  return (
    <div className="mt-6">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="font-semibold text-slate-950">Line items</h3>
        <Button onClick={onAdd} size="sm" variant="secondary"><Plus size={14} /> Add row</Button>
      </div>
      <div className="overflow-x-auto thin-scrollbar">
        <table className="w-full min-w-[1100px] text-left text-xs">
          <thead className="border-b border-slate-200 text-slate-500">
            <tr>{fields.map((field) => <th className="px-2 py-2" key={field}>{field}</th>)}<th /></tr>
          </thead>
          <tbody>
            {items.map((item, row) => (
              <tr className="border-b border-slate-100" key={row}>
                {fields.map((field) => (
                  <td className="p-1" key={field}>
                    <input className="w-full rounded-lg border border-slate-200 px-2 py-1 outline-none focus:border-slate-400" onChange={(event) => onUpdate(row, field, event.target.value)} value={String(item[field] ?? "")} />
                  </td>
                ))}
                <td><Button aria-label="Remove line item" onClick={() => onRemove(row)} size="sm" variant="ghost"><Trash2 size={14} /></Button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function GenericKeyValueForm({ payload, setPayload }: Readonly<{ payload: Record<string, unknown>; setPayload: (payload: Record<string, unknown>) => void }>) {
  const entries = Object.entries(payload).filter(([, value]) => typeof value !== "object");
  return (
    <div className="mt-6 space-y-3">
      {entries.map(([key, value]) => (
        <div className="grid gap-3 md:grid-cols-[220px_1fr_auto]" key={key}>
          <Input label="Key" value={key} readOnly />
          <Input label="Value" onChange={(event) => setPayload({ ...payload, [key]: event.target.value })} value={String(value ?? "")} />
          <Button className="self-end" onClick={() => {
            const next = { ...payload };
            delete next[key];
            setPayload(next);
          }} variant="ghost"><Trash2 size={16} /></Button>
        </div>
      ))}
      <Button onClick={() => setPayload({ ...payload, new_field: "" })} variant="secondary"><Plus size={16} /> Add field</Button>
    </div>
  );
}
