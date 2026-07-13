"use client";

import { FileText, FileUp, RotateCcw } from "lucide-react";
import Link from "next/link";
import { DragEvent, KeyboardEvent, useRef, useState } from "react";
import { AppShell } from "@/components/shell/AppShell";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { pushToast } from "@/components/ui/ToastProvider";
import { uploadDocumentWithProgress } from "@/lib/api";
import { useUploadStore } from "@/stores/uploadStore";

const TERMINAL = new Set(["completed", "awaiting_review", "failed", "cancelled"]);

export default function UploadPage() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const uploads = useUploadStore((state) => state.uploads);
  const addFiles = useUploadStore((state) => state.addFiles);
  const setProgress = useUploadStore((state) => state.setUploadProgress);
  const attachJob = useUploadStore((state) => state.attachJob);
  const setError = useUploadStore((state) => state.setError);
  const clearFinished = useUploadStore((state) => state.clearFinished);

  async function startUploads(files: File[]) {
    const accepted = files.filter((file) => file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf"));
    if (!accepted.length) {
      pushToast({ tone: "warning", title: "No PDFs selected", description: "LedgerLens accepts PDF documents for this workflow.", durationMs: 3000 });
      return;
    }
    const created = addFiles(accepted);
    for (const upload of created) {
      void uploadDocumentWithProgress(upload.file, (event) => setProgress(upload.localId, event.pct))
        .then((payload) => {
          attachJob(upload.localId, payload);
          pushToast({ tone: "success", title: "Document queued", description: payload.job_id, durationMs: 2500 });
        })
        .catch((err) => setError(upload.localId, err instanceof Error ? err.message : "Upload failed"));
    }
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    void startUploads(Array.from(event.dataTransfer.files));
  }

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      inputRef.current?.click();
    }
  }

  return (
    <AppShell>
      <div className="grid gap-5 xl:grid-cols-[400px_1fr]">
        <Card>
          <div className="flex items-center gap-3">
            <div className="flex size-11 items-center justify-center rounded-xl bg-slate-950 text-white">
              <FileUp size={20} />
            </div>
            <div>
              <h2 className="font-semibold text-slate-950">Document intake</h2>
              <p className="text-sm text-slate-500">Single or batch upload with resumable job polling.</p>
            </div>
          </div>
          <div
            aria-label="Upload PDF documents"
            className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed px-4 py-12 text-center outline-none transition focus-ring ${
              dragging ? "border-slate-900 bg-slate-100" : "border-slate-300 bg-slate-50 hover:bg-slate-100"
            }`}
            onClick={() => inputRef.current?.click()}
            onDragLeave={() => setDragging(false)}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDrop={onDrop}
            onKeyDown={onKeyDown}
            role="button"
            tabIndex={0}
          >
            <FileText className="text-slate-400" size={32} />
            <span className="mt-3 text-sm font-semibold text-slate-800">Drop PDFs or press Enter</span>
            <span className="mt-1 text-xs text-slate-500">Uploads are tracked independently and polling pauses while the tab is hidden.</span>
            <input
              accept="application/pdf"
              className="hidden"
              multiple
              onChange={(event) => void startUploads(Array.from(event.target.files ?? []))}
              ref={inputRef}
              type="file"
            />
          </div>
          <Button className="mt-4" fullWidth onClick={clearFinished} variant="secondary">
            <RotateCcw size={16} />
            Clear completed
          </Button>
        </Card>

        <Card>
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold text-slate-950">Uploaded files</h2>
              <p className="text-sm text-slate-500">Cards update from upload progress and job-status polling.</p>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">{uploads.length} active</span>
          </div>
          <div className="mt-5 space-y-3">
            {uploads.length === 0 ? <EmptyState title="No documents uploaded" description="Drop a PDF or use the file picker to begin." /> : null}
            {uploads.map((upload) => {
              const status = upload.job?.status;
              const terminal = status ? TERMINAL.has(status) : false;
              return (
                <div className="rounded-xl border border-slate-200 p-4" key={upload.localId}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-slate-950">{upload.file.name}</div>
                      <p className="mt-1 text-xs text-slate-500">
                        {upload.jobId ?? "Uploading"} Â· {upload.stage}
                      </p>
                    </div>
                    <StatusBadge status={status ?? upload.stage} />
                  </div>
                  <ProgressBar className="mt-4" label="Progress" showValue value={upload.job?.progress_pct ?? upload.uploadProgress} />
                  {upload.error ? <p className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{upload.error}</p> : null}
                  <div className="mt-4 flex flex-wrap gap-2">
                    <Button disabled={!terminal || !upload.jobId} size="sm" variant="secondary">
                      <Link href={upload.jobId ? `/review?job=${encodeURIComponent(upload.jobId)}` : "/review"}>Review</Link>
                    </Button>
                    <Button disabled={!upload.jobId} size="sm" variant="ghost">
                      <Link href="/insights">Insights</Link>
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
