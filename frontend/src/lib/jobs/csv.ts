import type { JobResult } from "@/lib/types";

const COLUMNS = [
  "job_id",
  "document_id",
  "doc_type",
  "status",
  "finalized_at",
  "overall_confidence",
  "auto_approved",
  "invoice_number",
  "invoice_date",
  "seller_name",
  "seller_gstin",
  "buyer_name",
  "buyer_gstin",
  "place_of_supply",
  "currency",
  "subtotal",
  "total_tax",
  "grand_total",
  "amount_in_words",
  "irn",
  "ack_number",
  "ack_date",
  "line_sl_no",
  "line_description",
  "line_hsn_sac",
  "line_quantity",
  "line_unit_price",
  "line_taxable_value",
  "line_cgst_amount",
  "line_sgst_amount",
  "line_igst_amount",
  "line_total",
  "payload_json"
] as const;

const MONEY = new Set([
  "subtotal",
  "total_tax",
  "grand_total",
  "line_unit_price",
  "line_taxable_value",
  "line_cgst_amount",
  "line_sgst_amount",
  "line_igst_amount",
  "line_total",
  "payload_json"
]);

function isoDate(value: unknown) {
  if (value === null || value === undefined || value === "") return "";
  const original = String(value);
  const date = new Date(original);
  if (Number.isNaN(date.getTime())) return original;
  return date.toISOString().slice(0, 10);
}

function formatValue(key: string, value: unknown) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (MONEY.has(key) && typeof value === "number") return value.toFixed(2);
  if (key.endsWith("_date") || key === "invoice_date" || key === "finalized_at") return isoDate(value);
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function escapeCsv(value: string) {
  if (/[",\n\r]/.test(value)) return `"${value.replaceAll('"', '""')}"`;
  return value;
}

function row(values: Record<string, unknown>) {
  return COLUMNS.map((column) => escapeCsv(formatValue(column, values[column]))).join(",");
}

export function buildCsv(jobs: JobResult[]): string {
  const rows = [COLUMNS.join(",")];
  for (const job of jobs) {
    const base = {
      job_id: job.job_id,
      document_id: job.document_id,
      doc_type: job.doc_type,
      status: job.finalized_by,
      finalized_at: job.finalized_at,
      overall_confidence: job.overall_confidence,
      auto_approved: job.auto_approved,
      ...job.payload
    };
    const lineItems = Array.isArray(job.payload.line_items) ? (job.payload.line_items as Record<string, unknown>[]) : [];
    if (job.doc_type === "gst_invoice" || job.doc_type === "tax_invoice") {
      for (const item of lineItems.length ? lineItems : [{}]) {
        rows.push(
          row({
            ...base,
            line_sl_no: item.sl_no,
            line_description: item.description,
            line_hsn_sac: item.hsn_sac,
            line_quantity: item.quantity,
            line_unit_price: item.unit_price,
            line_taxable_value: item.taxable_value,
            line_cgst_amount: item.cgst_amount,
            line_sgst_amount: item.sgst_amount,
            line_igst_amount: item.igst_amount,
            line_total: item.total
          })
        );
      }
    } else {
      rows.push(row({ ...base, payload_json: JSON.stringify(job.payload) }));
    }
  }
  return `\ufeff${rows.join("\r\n")}\r\n`;
}

export function exportCsv(jobs: JobResult[]) {
  const blob = new Blob([buildCsv(jobs)], { type: "text/csv;charset=utf-8" });
  downloadBlob(blob, `ledgerlens-jobs-${new Date().toISOString().slice(0, 10)}.csv`);
}

export function exportJson(jobs: JobResult[]) {
  const blob = new Blob([JSON.stringify(jobs, null, 2)], { type: "application/json;charset=utf-8" });
  downloadBlob(blob, `ledgerlens-jobs-${new Date().toISOString().slice(0, 10)}.json`);
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
