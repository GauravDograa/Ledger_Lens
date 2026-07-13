"use client";

import { Loader2 } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getToken } from "@/lib/auth";

/**
 * Renders children only after a session token is present.
 * Replaces the inline "Loading secure console..." string in AppShell.
 */
export function Spinner({ children }: Readonly<{ children: ReactNode }>) {
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (pathname === "/login") {
      queueMicrotask(() => setReady(true));
      return;
    }
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    queueMicrotask(() => setReady(true));
  }, [pathname, router]);

  if (!ready) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 text-sm font-medium text-slate-500">
        <span className="inline-flex items-center gap-2">
          <Loader2 className="animate-spin" size={18} />
          Loading LedgerLensâ€¦
        </span>
      </main>
    );
  }

  return <>{children}</>;
}
