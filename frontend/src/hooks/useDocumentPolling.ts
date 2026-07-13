"use client";

import { useCallback } from "react";
import { getJobResult, getJobStatus } from "@/lib/api";
import { useUploadStore } from "@/stores/uploadStore";
import { useInterval } from "./useInterval";
import { useVisibility } from "./useVisibility";

const TERMINAL = new Set(["completed", "failed", "cancelled", "awaiting_review"]);

export function useDocumentPolling(intervalMs = 1000) {
  const visible = useVisibility();
  const uploads = useUploadStore((state) => state.uploads);
  const updateJob = useUploadStore((state) => state.updateJob);
  const setResult = useUploadStore((state) => state.setResult);
  const setError = useUploadStore((state) => state.setError);

  const tick = useCallback(() => {
    for (const upload of uploads) {
      if (!upload.jobId) continue;
      if (upload.job && TERMINAL.has(upload.job.status)) continue;
      void getJobStatus(upload.jobId)
        .then(async (job) => {
          updateJob(upload.localId, job);
          if (TERMINAL.has(job.status)) {
            try {
              const result = await getJobResult(job.id);
              setResult(upload.localId, result);
            } catch {
              // A terminal job can still have no result on the real backend.
            }
          }
        })
        .catch((err) => setError(upload.localId, err instanceof Error ? err.message : "Polling failed"));
    }
  }, [setError, setResult, updateJob, uploads]);

  useInterval(tick, visible ? intervalMs : null);

  return { visible, refreshNow: tick };
}
