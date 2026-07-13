import { getToken } from "./auth";
import type { Job, JobList, JobResult, JobStatus, OperationalMetrics } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

type RequestOptions = RequestInit & {
  auth?: boolean;
};

type ApiErrorBody = {
  detail?: string | { msg?: string; message?: string } | Array<{ msg?: string; message?: string }>;
  message?: string;
  error?: { message?: string };
};

function extractErrorMessage(status: number, body: string): string {
  if (!body) return `Request failed with status ${status}`;
  try {
    const parsed = JSON.parse(body) as ApiErrorBody;
    if (typeof parsed === "object" && parsed) {
      if (parsed.error?.message) return parsed.error.message;
      if (parsed.message) return parsed.message;
      if (typeof parsed.detail === "string") return parsed.detail;
      if (Array.isArray(parsed.detail) && parsed.detail[0]) {
        return parsed.detail[0].msg || parsed.detail[0].message || body;
      }
      if (parsed.detail && typeof parsed.detail === "object" && !Array.isArray(parsed.detail)) {
        return parsed.detail.msg || parsed.detail.message || body;
      }
    }
  } catch {
    // body wasn't JSON; fall through.
  }
  return body;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (options.auth !== false) {
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store"
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new ApiError(response.status, extractErrorMessage(response.status, detail));
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function login(username: string, password: string) {
  return apiFetch<{
    access_token: string;
    token_type: string;
    expires_in: number;
    user: { username: string; role: string };
  }>("/auth/login", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ username, password })
  });
}

export const getMetrics = () => apiFetch<OperationalMetrics>("/ops/metrics");

export type ListJobsParams = {
  status?: JobStatus | string;
  page?: number;
  pageSize?: number;
};

export function listJobs(params: ListJobsParams = {}): Promise<JobList> {
  const page = params.page ?? 1;
  const pageSize = Math.min(100, Math.max(1, params.pageSize ?? 30));
  const search = new URLSearchParams();
  search.set("page", String(page));
  search.set("page_size", String(pageSize));
  if (params.status) search.set("status", params.status);
  return apiFetch<JobList>(`/jobs?${search.toString()}`);
}

export const getJobStatus = (jobId: string) => apiFetch<Job>(`/jobs/${jobId}`);
export const getJobResult = (jobId: string) => apiFetch<JobResult>(`/jobs/${jobId}/result`);
export const resumeJob = (jobId: string) => apiFetch(`/jobs/${jobId}/resume`, { method: "POST" });

export function uploadDocument(file: File) {
  const body = new FormData();
  body.append("file", file);
  return apiFetch<{ document_id: string; job_id: string; status_url: string }>("/documents", {
    method: "POST",
    body
  });
}

export type UploadProgressEvent = {
  loaded: number;
  total: number;
  pct: number;
};

export function uploadDocumentWithProgress(
  file: File,
  onProgress?: (event: UploadProgressEvent) => void
): Promise<{ document_id: string; job_id: string; status_url: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/documents`);
    const token = getToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

    xhr.upload.onprogress = (event) => {
      if (!onProgress || !event.lengthComputable) return;
      onProgress({
        loaded: event.loaded,
        total: event.total,
        pct: Math.round((event.loaded / event.total) * 100)
      });
    };

    xhr.onerror = () => {
      reject(new ApiError(0, "Network error during upload"));
    };

    xhr.onload = () => {
      const text = xhr.responseText || "";
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(text));
        } catch {
          reject(new ApiError(xhr.status, "Invalid JSON returned by server"));
        }
      } else {
        reject(new ApiError(xhr.status, extractErrorMessage(xhr.status, text)));
      }
    };

    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

export function submitReview(jobId: string, corrections: Record<string, unknown>, notes: string) {
  return apiFetch(`/jobs/${jobId}/review`, {
    method: "POST",
    body: JSON.stringify({ decision: "corrections", corrections, notes })
  });
}
