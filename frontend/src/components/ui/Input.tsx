"use client";

import { forwardRef, InputHTMLAttributes } from "react";
import { clsx } from "@/lib/clsx";

export type InputType = "text" | "number" | "date" | "email" | "password";

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label?: string;
  hint?: string;
  error?: string;
  inputType?: InputType;
  suffix?: string;
};

const baseField =
  "w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 outline-none focus:border-slate-400 focus:ring-2 focus:ring-slate-200 disabled:bg-slate-50 disabled:text-slate-400";

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, hint, error, className, inputType, suffix, id, ...rest },
  ref
) {
  const inputId = id ?? rest.name ?? `field-${rest.placeholder ?? Math.random().toString(36).slice(2, 8)}`;
  return (
    <label className={clsx("block text-sm", className)} htmlFor={inputId}>
      {label ? <span className="font-medium text-slate-700">{label}</span> : null}
      <span className="relative mt-1 block">
        <input
          aria-invalid={Boolean(error) || undefined}
          className={clsx(baseField, error && "border-rose-300 focus:border-rose-400 focus:ring-rose-200", suffix && "pr-12")}
          id={inputId}
          ref={ref}
          type={inputType ?? rest.type ?? "text"}
          {...rest}
        />
        {suffix ? (
          <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-xs text-slate-500">{suffix}</span>
        ) : null}
      </span>
      {error ? <span className="mt-1 block text-xs text-rose-600">{error}</span> : hint ? <span className="mt-1 block text-xs text-slate-500">{hint}</span> : null}
    </label>
  );
});
