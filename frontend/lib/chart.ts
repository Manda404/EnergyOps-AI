import type { ChartArtifact } from "./types";

// Column names the backend analyses use, in priority order, when the chart spec is missing.
const NAME_KEYS = ["station_name", "payment_scheme", "response_code", "category", "region", "queue", "technician_team", "station_id"];
const VALUE_KEYS = ["incident_count", "decline_rate_pct", "occurrences", "transactions", "amount_at_risk", "gross_sales", "liters_sold", "overdue_tickets", "open_interventions"];

export function toChartRows(artifact?: ChartArtifact | null): { name: string; value: number }[] {
  const rows = artifact?.rows ?? [];
  const x = artifact?.chart?.x;
  const y = artifact?.chart?.y;
  const grouped = new Map<string, number>();
  for (const row of rows) {
    const nameKey = x && x in row ? x : NAME_KEYS.find((key) => key in row);
    const valueKey = y && y in row ? y : VALUE_KEYS.find((key) => key in row);
    if (!nameKey || !valueKey) continue;
    const value = Number(row[valueKey]);
    if (!Number.isFinite(value)) continue;
    const name = String(row[nameKey]);
    grouped.set(name, (grouped.get(name) ?? 0) + value);
  }
  const points = Array.from(grouped, ([name, value]) => ({ name, value }));
  // A trend keeps its time order and every point; a ranking keeps the top 10.
  if (artifact?.chart?.type === "line") return points.map((p) => ({ ...p, name: toHour(p.name) }));
  return points.sort((a, b) => b.value - a.value).slice(0, 10);
}

/** "2026-12-19T03:00:00" → "03:00"; any other label is kept as is. */
function toHour(label: string): string {
  return /T\d{2}:\d{2}/.test(label) ? label.slice(11, 16) : label;
}
