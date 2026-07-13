"use client";

import { create } from "zustand";
import type { Job, JobResult, UploadedFile } from "@/lib/types";

type UploadState = {
  uploads: UploadedFile[];
  addFiles: (files: File[]) => UploadedFile[];
  setUploadProgress: (localId: string, uploadProgress: number) => void;
  attachJob: (localId: string, payload: { document_id: string; job_id: string; status_url: string }) => void;
  updateJob: (localId: string, job: Job) => void;
  setResult: (localId: string, result: JobResult) => void;
  setError: (localId: string, error: string) => void;
  markReviewed: (localId: string) => void;
  clearFinished: () => void;
};

function stageFrom(job?: Job, uploadProgress = 0) {
  if (!job) return uploadProgress < 100 ? "uploading" : "queued";
  if (job.status === "awaiting_review") return "needs review";
  if (job.status === "completed") return "completed";
  if (job.status === "failed") return "failed";
  return job.current_node ?? job.status;
}

export const useUploadStore = create<UploadState>((set, get) => ({
  uploads: [],
  addFiles: (files) => {
    const now = Date.now();
    const next = files.map((file, index) => ({
      localId: `${now}-${index}-${Math.random().toString(36).slice(2, 8)}`,
      file,
      uploadProgress: 0,
      stage: "uploading",
      error: null
    }));
    set((state) => ({ uploads: [...next, ...state.uploads] }));
    return next;
  },
  setUploadProgress: (localId, uploadProgress) =>
    set((state) => ({
      uploads: state.uploads.map((item) =>
        item.localId === localId ? { ...item, uploadProgress, stage: stageFrom(item.job, uploadProgress) } : item
      )
    })),
  attachJob: (localId, payload) =>
    set((state) => ({
      uploads: state.uploads.map((item) =>
        item.localId === localId
          ? {
              ...item,
              uploadProgress: 100,
              documentId: payload.document_id,
              jobId: payload.job_id,
              statusUrl: payload.status_url,
              stage: "queued"
            }
          : item
      )
    })),
  updateJob: (localId, job) =>
    set((state) => ({
      uploads: state.uploads.map((item) =>
        item.localId === localId ? { ...item, job, stage: stageFrom(job, item.uploadProgress) } : item
      )
    })),
  setResult: (localId, result) =>
    set((state) => ({
      uploads: state.uploads.map((item) => (item.localId === localId ? { ...item, result } : item))
    })),
  setError: (localId, error) =>
    set((state) => ({
      uploads: state.uploads.map((item) => (item.localId === localId ? { ...item, error, stage: "failed" } : item))
    })),
  markReviewed: (localId) =>
    set((state) => ({
      uploads: state.uploads.map((item) => (item.localId === localId ? { ...item, reviewed: true } : item))
    })),
  clearFinished: () =>
    set({
      uploads: get().uploads.filter((item) => !item.reviewed && item.job?.status !== "completed")
    })
}));
