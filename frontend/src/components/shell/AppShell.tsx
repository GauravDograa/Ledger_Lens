"use client";

import { Menu, RefreshCw } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getSessionRole, getSessionUser, getToken } from "@/lib/auth";
import { useDocumentPolling } from "@/hooks/useDocumentPolling";
import { Sidebar } from "./Sidebar";

const titles: Record<string, string> = {
  "/upload": "Document Intake",
  "/review": "Human Review",
  "/insights": "Insights & Export",
  "/dashboard": "Operations",
  "/admin/benchmarks": "Benchmark Lab"
};

type AppShellProps = {
  children: React.ReactNode;
  requiredRoles?: ReadonlyArray<string>;
};

export function AppShell({ children, requiredRoles }: Readonly<AppShellProps>) {
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState("operator");
  const [role, setRole] = useState("guest");
  useDocumentPolling();

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    const currentRole = getSessionRole();
    if (requiredRoles?.length && !requiredRoles.includes(currentRole)) {
      router.replace("/upload");
      return;
    }
    queueMicrotask(() => {
      setUser(getSessionUser()?.username ?? "operator");
      setRole(currentRole);
      setReady(true);
    });
  }, [requiredRoles, router]);

  if (!ready) {
    return <main className="grid min-h-screen place-items-center bg-slate-50 text-sm font-medium text-slate-500">Loading secure console...</main>;
  }

  return (
    <div className="flex min-h-screen bg-slate-100">
      <Sidebar role={role} />
      <main className="min-w-0 flex-1 p-3 sm:p-5">
        <div className="min-h-[calc(100vh-2.5rem)] rounded-3xl border border-slate-200 bg-white shadow-sm">
          <header className="flex items-center justify-between border-b border-slate-200 px-4 py-4 sm:px-6">
            <div className="flex items-center gap-3">
              <button className="inline-flex size-10 items-center justify-center rounded-xl border border-slate-200 text-slate-600 lg:hidden" type="button">
                <Menu size={18} />
              </button>
              <div>
                <h1 className="text-xl font-semibold text-slate-950">{titles[pathname] ?? "LedgerLens AI"}</h1>
                <p className="text-sm text-slate-500">Signed in as {user} · {role}</p>
              </div>
            </div>
            <button
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-ring"
              onClick={() => window.location.reload()}
              type="button"
            >
              <RefreshCw size={16} />
              Refresh
            </button>
          </header>
          <div className="p-4 sm:p-6">{children}</div>
        </div>
      </main>
    </div>
  );
}