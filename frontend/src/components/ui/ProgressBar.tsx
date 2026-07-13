"use client";

import { clsx } from "@/lib/clsx";

export type ProgressTone = "brand" | "success" | "warning" | "danger" | "info" | "muted";

type ProgressBarProps = {
  value: number; // 0..100
  tone?: ProgressTone;
  size?: "sm" | "md";
  label?: string;
  showValue?: boolean;
  className?: string;
};

const TONE: Record<ProgressTone, string> = {
  brand: "bg-[var(--color-brand-500)]",
  success: "bg-[var(--color-success-500)]",
  warning: "bg-[var(--color-warning-500)]",
  danger: "bg-[var(--color-danger-500)]",
  info: "bg-[var(--color-info-500)]",
  muted: "bg-slate-400"
};

export function ProgressBar({ value, tone = "brand", size = "md", label, showValue, className }: Readonly<ProgressBarProps>) {
  const safe = Math.max(0, Math.min(100, value));
  return (
    <div className={clsx("w-full", className)}>
      {(label || showValue) && (
        <div className="mb-1 flex items-center justify-between text-xs text-slate-600">
          {label ? <span>{label}</span> : <span />}
          {showValue ? <span className="font-mono">{safe}%</span> : null}
        </div>
      )}
      <div
        aria-label={label ?? "progress"}
        aria-valuemax={100}
        aria-valuemin={0}
        aria-valuenow={safe}
        className={clsx(
          "w-full overflow-hidden rounded-full bg-slate-200",
          size === "sm" ? "h-1.5" : "h-2"
        )}
        role="progressbar"
      >
        <div
          className={clsx("h-full rounded-full transition-[width] duration-500", TONE[tone])}
          style={{ width: `${safe}%` }}
        />
      </div>
    </div>
  );
}
