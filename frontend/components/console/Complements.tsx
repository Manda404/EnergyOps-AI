"use client";

import { ExternalLink, FileText } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { toChartRows } from "@/lib/chart";
import type { Artifacts } from "@/lib/store";
import { formatScore } from "@/lib/utils";

/** Chart, SQL and sources of one answer, shown under it in the chat. */
export function Complements({ artifacts }: { artifacts: Artifacts }) {
  const chartRows = toChartRows(artifacts.chart);
  if (!artifacts.sql && chartRows.length === 0 && artifacts.sources.length === 0) return null;

  return (
    <div className="my-2 space-y-3 border-t border-line pt-3">
      {chartRows.length > 0 && (
        <figure>
          <figcaption className="mb-1 text-sm font-medium text-text">{artifacts.chart?.summary ?? "Résultat de l'analyse"}</figcaption>
          {artifacts.chart?.chart?.type === "line" ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartRows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
                  <CartesianGrid vertical={false} stroke="var(--color-grid)" />
                  <XAxis dataKey="name" tick={{ fill: "var(--color-muted)", fontSize: 11 }} axisLine={{ stroke: "var(--color-line)" }} tickLine={false} minTickGap={16} />
                  <YAxis width={40} tick={{ fill: "var(--color-muted)", fontSize: 11 }} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={{ fontSize: 12, borderColor: "var(--color-line)" }} />
                  <Line dataKey="value" name="valeur" stroke="var(--color-primary)" strokeWidth={2} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
          /* Horizontal bars: station names stay readable on the axis. */
          <div style={{ height: chartRows.length * 40 + 24 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartRows} layout="vertical" margin={{ top: 4, right: 16, bottom: 0, left: 0 }}>
                <CartesianGrid horizontal={false} stroke="var(--color-grid)" />
                <XAxis type="number" tick={{ fill: "var(--color-muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="name" width={180} interval={0} tick={{ fill: "var(--color-text)", fontSize: 12 }} axisLine={{ stroke: "var(--color-line)" }} tickLine={false} />
                <Tooltip cursor={{ fill: "var(--color-primary-tint)" }} contentStyle={{ fontSize: 12, borderColor: "var(--color-line)" }} />
                <Bar dataKey="value" name="valeur" fill="var(--color-primary)" radius={[0, 3, 3, 0]} barSize={20} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          )}
        </figure>
      )}

      {artifacts.sql && (
        <details>
          <summary className="cursor-pointer text-sm text-muted">
            Requête SQL · {artifacts.sql.row_count.toLocaleString("fr-FR")} ligne(s)
          </summary>
          <pre className="mt-1 max-h-48 overflow-auto rounded-md bg-code-bg p-2.5 font-mono text-[12px] leading-relaxed whitespace-pre-wrap text-code-text">
            {artifacts.sql.query}
          </pre>
        </details>
      )}

      {artifacts.sources.map((group) => (
        <div key={group.origin}>
          <p className="mb-1 text-sm text-muted">{group.origin === "web" ? "Sources web" : "Sources documentaires"}</p>
          <ul className="grid gap-1.5 sm:grid-cols-2">
            {group.items.map((item, i) => (
              <li key={`${item.title}-${i}`} className="rounded-md border border-line px-2.5 py-1.5 text-sm">
                <div className="flex items-start gap-2">
                  {item.url ? <ExternalLink size={14} className="mt-0.5 shrink-0 text-primary" aria-hidden /> : <FileText size={14} className="mt-0.5 shrink-0 text-primary" aria-hidden />}
                  {item.url ? (
                    <a href={item.url} target="_blank" rel="noreferrer" className="min-w-0 flex-1 break-words text-primary underline-offset-2 hover:underline">
                      {item.title}
                    </a>
                  ) : (
                    <span className="min-w-0 flex-1 break-words">{item.title}</span>
                  )}
                  {item.score != null && <span className="font-mono text-xs text-muted">{formatScore(item.score)}</span>}
                </div>
                <p className="mt-0.5 pl-[22px] font-mono text-[11px] text-muted">
                  {item.url ? new URL(item.url).hostname : `page ${item.page ?? "—"}`}
                </p>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
