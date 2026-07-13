import { clsx } from "@/lib/clsx";

export function Card({ className, children }: Readonly<{ className?: string; children: React.ReactNode }>) {
  return <section className={clsx("rounded-xl border border-slate-200 bg-white p-5 shadow-sm", className)}>{children}</section>;
}
