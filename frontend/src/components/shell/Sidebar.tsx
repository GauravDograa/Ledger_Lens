"use client";

import { BarChart3, ClipboardCheck, FileText, Gauge, LayoutDashboard, LogOut, ShieldCheck, UploadCloud } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearSession } from "@/lib/auth";
import { clsx } from "@/lib/clsx";

const items = [
  { href: "/upload", label: "Upload", icon: UploadCloud },
  { href: "/review", label: "Review", icon: ClipboardCheck },
  { href: "/insights", label: "Insights", icon: BarChart3 },
  { href: "/dashboard", label: "Operations", icon: LayoutDashboard, roles: ["admin"] },
  { href: "/admin/benchmarks", label: "Benchmarks", icon: FileText, roles: ["admin"] }
];

export function Sidebar({ role = "guest" }: Readonly<{ role?: string }>) {
  const pathname = usePathname();
  const router = useRouter();
  const visibleItems = items.filter((item) => !item.roles || item.roles.includes(role));

  return (
    <aside className="hidden h-screen w-72 shrink-0 border-r border-slate-200 bg-white px-4 py-5 lg:block">
      <div className="flex items-center gap-3 px-2">
        <div className="flex size-11 items-center justify-center rounded-2xl bg-slate-950 text-white">
          <ShieldCheck size={22} />
        </div>
        <div>
          <div className="text-base font-semibold text-slate-950">LedgerLens AI</div>
          <div className="text-xs font-medium text-slate-500">Autonomous document ops</div>
        </div>
      </div>

      <div className="mt-8 rounded-2xl border border-slate-200 bg-slate-50 p-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
          <Gauge size={14} />
          Production Console
        </div>
        <p className="mt-2 text-sm leading-5 text-slate-600">Agent routing, MCP validation, human review, exports, and observability in one operator surface.</p>
      </div>

      <nav className="mt-7 space-y-1">
        {visibleItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              className={clsx(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition focus-ring",
                active ? "bg-slate-950 text-white shadow-sm" : "text-slate-600 hover:bg-slate-100 hover:text-slate-950"
              )}
              href={item.href}
              key={item.href}
            >
              <Icon size={18} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <button
        className="mt-8 flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-950 focus-ring"
        onClick={() => {
          clearSession();
          router.replace("/login");
        }}
        type="button"
      >
        <LogOut size={18} />
        Sign out
      </button>
    </aside>
  );
}