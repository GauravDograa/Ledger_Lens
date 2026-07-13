"use client";

import { create } from "zustand";
import { useEffect } from "react";
import { CheckCircle2, AlertTriangle, X, Info, XCircle } from "lucide-react";
import type { ToastMessage, ToastTone } from "@/lib/types";
import { clsx } from "@/lib/clsx";

type ToastState = {
  toasts: ToastMessage[];
  push: (toast: Omit<ToastMessage, "id">) => string;
  dismiss: (id: string) => void;
  clear: () => void;
};

const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (toast) => {
    const id = `toast-${Math.random().toString(36).slice(2, 10)}`;
    set((state) => ({ toasts: [...state.toasts, { ...toast, id }] }));
    return id;
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  clear: () => set({ toasts: [] })
}));

export function useToasts() {
  return useToastStore((state) => state.toasts);
}

export function pushToast(toast: Omit<ToastMessage, "id">) {
  return useToastStore.getState().push(toast);
}

const TONE: Record<ToastTone, { wrap: string; icon: typeof Info }> = {
  info: { wrap: "border-sky-200 bg-sky-50 text-sky-900", icon: Info },
  success: { wrap: "border-emerald-200 bg-emerald-50 text-emerald-900", icon: CheckCircle2 },
  warning: { wrap: "border-amber-200 bg-amber-50 text-amber-900", icon: AlertTriangle },
  danger: { wrap: "border-rose-200 bg-rose-50 text-rose-900", icon: XCircle }
};

function ToastItem({ toast }: { toast: ToastMessage }) {
  const dismiss = useToastStore((state) => state.dismiss);
  const tone = TONE[toast.tone] ?? TONE.info;
  const Icon = tone.icon;
  useEffect(() => {
    if (!toast.durationMs) return;
    const timer = setTimeout(() => dismiss(toast.id), toast.durationMs);
    return () => clearTimeout(timer);
  }, [dismiss, toast.durationMs, toast.id]);
  return (
    <div
      className={clsx(
        "pointer-events-auto flex w-[min(360px,calc(100vw-2rem))] items-start gap-3 rounded-2xl border px-4 py-3 shadow-sm",
        tone.wrap
      )}
      role="status"
    >
      <Icon className="mt-0.5 shrink-0" size={18} />
      <div className="min-w-0 flex-1">
        <div className="text-sm font-semibold">{toast.title}</div>
        {toast.description ? <div className="mt-0.5 text-xs leading-5 opacity-80">{toast.description}</div> : null}
      </div>
      <button
        aria-label="Dismiss notification"
        className="rounded-md p-1 text-current/70 hover:bg-black/5"
        onClick={() => dismiss(toast.id)}
        type="button"
      >
        <X size={14} />
      </button>
    </div>
  );
}

export function ToastViewport() {
  const toasts = useToasts();
  return (
    <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4">
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} />
      ))}
    </div>
  );
}

export function ToastProvider({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <>
      {children}
      <ToastViewport />
    </>
  );
}
