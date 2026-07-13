"use client";

import { forwardRef, TextareaHTMLAttributes } from "react";
import { clsx } from "@/lib/clsx";

type TextareaProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label?: string;
  hint?: string;
  error?: string;
};

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(function Textarea(
  { label, hint, error, className, id, ...rest },
  ref
) {
  const fieldId = id ?? rest.name ?? `textarea-${Math.random().toString(36).slice(2, 8)}`;
  return (
    <label className={clsx("block text-sm", className)} htmlFor={fieldId}>
      {label ? <span className="font-medium text-slate-700">{label}</span> : null}
      <textarea
        aria-invalid={Boolean(error) || undefined}
        className={clsx(
          "mt-1 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-400 focus:ring-2 focus:ring-slate-200 disabled:bg-slate-50",
          error && "border-rose-300 focus:border-rose-400 focus:ring-rose-200"
        )}
        id={fieldId}
        ref={ref}
        {...rest}
      />
      {error ? <span className="mt-1 block text-xs text-rose-600">{error}</span> : hint ? <span className="mt-1 block text-xs text-slate-500">{hint}</span> : null}
    </label>
  );
});
