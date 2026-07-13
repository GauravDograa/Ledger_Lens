import { clsx } from "@/lib/clsx";

export function Skeleton({ className }: Readonly<{ className?: string }>) {
  return <div aria-hidden className={clsx("animate-pulse rounded-lg bg-slate-200/80", className)} />;
}
