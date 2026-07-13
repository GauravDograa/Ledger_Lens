"use client";

import { LockKeyhole, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { login } from "@/lib/api";
import { saveSession } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("admin@ledgerlens.ai");
  const [password, setPassword] = useState("LedgerLens@123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const session = await login(username, password);
      saveSession(session.access_token, session.user);
      router.replace("/upload");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="grid min-h-screen grid-cols-1 bg-slate-100 lg:grid-cols-[1fr_520px]">
      <section className="hidden border-r border-slate-200 bg-white p-10 lg:flex lg:flex-col lg:justify-between">
        <div className="flex items-center gap-3">
          <div className="flex size-12 items-center justify-center rounded-2xl bg-slate-950 text-white">
            <ShieldCheck size={24} />
          </div>
          <div>
            <div className="text-lg font-semibold text-slate-950">LedgerLens AI</div>
            <div className="text-sm text-slate-500">Autonomous enterprise document processing</div>
          </div>
        </div>
        <div className="max-w-2xl">
          <p className="text-sm font-semibold uppercase text-slate-500">Secure operator access</p>
          <h1 className="mt-4 text-5xl font-semibold leading-tight text-slate-950">Agentic document intelligence with production controls.</h1>
          <p className="mt-5 text-lg leading-8 text-slate-600">
            Upload invoices, route them through specialist agents, validate against MCP-style tools, inspect traces, and approve low-confidence cases.
          </p>
        </div>
        <div className="grid grid-cols-3 gap-3 text-sm">
          {["Supervisor agent", "MCP validation", "Human review"].map((item) => (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 font-medium text-slate-700" key={item}>
              {item}
            </div>
          ))}
        </div>
      </section>
      <section className="flex items-center justify-center p-5">
        <form className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-6 shadow-sm" onSubmit={onSubmit}>
          <div className="flex size-12 items-center justify-center rounded-2xl bg-slate-950 text-white">
            <LockKeyhole size={22} />
          </div>
          <h2 className="mt-6 text-2xl font-semibold text-slate-950">Sign in</h2>
          <p className="mt-2 text-sm text-slate-500">Use the local demo admin account from `.env.example`.</p>
          <label className="mt-6 block text-sm font-medium text-slate-700">
            Email
            <input
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 outline-none focus:border-slate-400"
              onChange={(event) => setUsername(event.target.value)}
              value={username}
            />
          </label>
          <label className="mt-4 block text-sm font-medium text-slate-700">
            Password
            <input
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2.5 outline-none focus:border-slate-400"
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              value={password}
            />
          </label>
          {error ? <p className="mt-4 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p> : null}
          <button className="mt-6 w-full rounded-xl bg-slate-950 px-4 py-3 text-sm font-semibold text-white hover:bg-slate-800" disabled={loading} type="submit">
            {loading ? "Signing in..." : "Enter console"}
          </button>
        </form>
      </section>
    </main>
  );
}
