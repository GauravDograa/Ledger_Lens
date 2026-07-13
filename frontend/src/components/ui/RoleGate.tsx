"use client";

import { ReactNode } from "react";
import { getSessionRole } from "@/lib/auth";

type RoleGateProps = {
  allow: ReadonlyArray<string>;
  fallback?: ReactNode;
  children: ReactNode;
};

export function RoleGate({ allow, fallback = null, children }: Readonly<RoleGateProps>) {
  const role = getSessionRole();
  return allow.includes(role) ? <>{children}</> : <>{fallback}</>;
}
