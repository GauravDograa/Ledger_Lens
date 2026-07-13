import type { JobResult } from "@/lib/types";
import { aggregateJobs } from "./aggregate";

function escapeHtml(value: unknown) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function buildPrintableHtml(jobs: JobResult[]) {
  const totals = aggregateJobs(jobs);
  const rows = jobs
    .map(
      (job) => `<tr>
        <td>${escapeHtml(job.job_id)}</td>
        <td>${escapeHtml(job.doc_type)}</td>
        <td>${Math.round(job.overall_confidence * 100)}%</td>
        <td>${escapeHtml(job.payload.invoice_number ?? job.payload.po_number ?? "-")}</td>
        <td>${escapeHtml(job.payload.seller_name ?? job.payload.vendor_name ?? "-")}</td>
        <td>${escapeHtml(job.payload.grand_total ?? job.payload.total_value ?? "-")}</td>
      </tr>`
    )
    .join("");

  return `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>LedgerLens AI Print View</title>
  <style>
    body { font-family: Arial, sans-serif; color: #0f172a; margin: 24px; }
    h1 { margin: 0 0 8px; }
    .muted { color: #64748b; }
    .tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 24px 0; }
    .tile { border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; }
    .tile strong { display: block; font-size: 24px; margin-top: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { border-bottom: 1px solid #e2e8f0; padding: 8px; text-align: left; vertical-align: top; }
    th { background: #f8fafc; }
    button { border: 0; border-radius: 8px; padding: 10px 14px; background: #020617; color: white; }
    @media print {
      @page { size: A4; margin: 14mm; }
      button { display: none; }
      body { margin: 0; }
      .tiles { grid-template-columns: repeat(2, 1fr); }
    }
  </style>
</head>
<body>
  <button onclick="window.print()">Print</button>
  <h1>LedgerLens AI Job Export</h1>
  <p class="muted">Generated ${new Date().toISOString()}</p>
  <section class="tiles">
    <div class="tile">Jobs<strong>${totals.total}</strong></div>
    <div class="tile">Line rows<strong>${totals.lineItemRows}</strong></div>
    <div class="tile">Auto approved<strong>${totals.autoApproved}</strong></div>
    <div class="tile">Avg confidence<strong>${Math.round(totals.avgConfidence * 100)}%</strong></div>
  </section>
  <table>
    <thead><tr><th>Job</th><th>Type</th><th>Confidence</th><th>Number</th><th>Party</th><th>Total</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>
  <script>
    window.addEventListener("beforeunload", () => {
      try { URL.revokeObjectURL(window.location.href); } catch {}
    });
  </script>
</body>
</html>`;
}

export function openPrintableHtml(jobs: JobResult[]) {
  const blob = new Blob([buildPrintableHtml(jobs)], { type: "text/html;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank", "noopener,noreferrer");
}
