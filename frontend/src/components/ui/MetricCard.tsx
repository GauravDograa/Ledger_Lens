import { clsx } from "@/lib/clsx";

export function MetricCard({
  label,
  value,
  helper,
  tone = "slate"
}: Readonly<{ label: string; value: string | number; helper?: string; tone?: "slate" | "emerald" | "amber" | "rose" }>) {
  const tones = {
    slate: "bg-slate-100 text-slate-700",
    emerald: "bg-emerald-50 text-emerald-700",
    amber: "bg-amber-50 text-amber-700",
    rose: "bg-rose-50 text-rose-700"
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className={clsx("mb-4 inline-flex rounded-lg px-2.5 py-1 text-xs font-semibold", tones[tone])}>{label}</div>
      <div className="text-2xl font-semibold tracking-normal text-slate-950">{value}</div>
      {helper ? <p className="mt-2 text-sm text-slate-500">{helper}</p> : null}
    </div>
  );
}
