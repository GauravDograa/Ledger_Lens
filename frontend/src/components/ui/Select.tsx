"use client";

import { forwardRef, SelectHTMLAttributes } from "react";
import { clsx } from "@/lib/clsx";

export type SelectOption = { value: string; label: string };

type SelectProps = SelectHTMLAttributes<HTMLSelectElement> & {
  label?: string;
  hint?: string;
  error?: string;
  options: ReadonlyArray<SelectOption>;
};

export const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  { label, hint, error, options, className, id, ...rest },
  ref
) {
  const selectId = id ?? rest.name ?? `select-${Math.random().toString(36).slice(2, 8)}`;
  return (
    <label className={clsx("block text-sm", className)} htmlFor={selectId}>
      {label ? <span className="font-medium text-slate-700">{label}</span> : null}
      <select
        aria-invalid={Boolean(error) || undefined}
        className={clsx(
          "mt-1 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-slate-400 focus:ring-2 focus:ring-slate-200 disabled:bg-slate-50",
          error && "border-rose-300 focus:border-rose-400 focus:ring-rose-200"
        )}
        id={selectId}
        ref={ref}
        {...rest}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      {error ? <span className="mt-1 block text-xs text-rose-600">{error}</span> : hint ? <span className="mt-1 block text-xs text-slate-500">{hint}</span> : null}
    </label>
  );
});
