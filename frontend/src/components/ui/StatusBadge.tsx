import { clsx } from "@/lib/clsx";

export function StatusBadge({ status }: Readonly<{ status?: string | null }>) {
  const value = status ?? "unknown";
  const tone =
    value === "completed"
      ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
      : value === "awaiting_review"
        ? "bg-amber-50 text-amber-700 ring-amber-200"
        : value === "failed"
          ? "bg-rose-50 text-rose-700 ring-rose-200"
          : "bg-slate-100 text-slate-700 ring-slate-200";

  return <span className={clsx("inline-flex rounded-full px-2 py-1 text-xs font-semibold ring-1", tone)}>{value.replace("_", " ")}</span>;
}
