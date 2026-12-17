"use client";

import { ExternalLink, FileText } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { toChartRows } from "@/lib/chart";
import { useRunStore } from "@/lib/store";
import { formatScore } from "@/lib/utils";

export function ComplementsPanel() {
  const synthesisDone = useRunStore((s) => s.nodeStats.synthesis?.status === "done");
  const artifacts = useRunStore((s) => s.artifacts);
  const chartRows = toChartRows(artifacts.chart);
  const hasContent = synthesisDone && (artifacts.sql || chartRows.length > 0 || artifacts.sources.length > 0);

  return (
    <Card className="min-h-0">
      <CardHeader>
        <CardTitle>Compléments</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {!hasContent && <p className="text-sm text-muted">Aucun résultat exécuté.</p>}

        {hasContent && chartRows.length > 0 && (
          <figure>
            <figcaption className="mb-1 text-xs text-muted">{artifacts.chart?.summary ?? "Résultat de l'analyse"}</figcaption>
            <div className="h-40">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartRows} margin={{ top: 4, right: 4, bottom: 0, left: -18 }}>
                  <CartesianGrid vertical={false} stroke="var(--color-grid)" />
                  <XAxis dataKey="name" tick={false} axisLine={{ stroke: "var(--color-line)" }} />
                  <YAxis tick={{ fill: "var(--color-muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip cursor={{ fill: "var(--color-primary-tint)" }} contentStyle={{ fontSize: 12, borderColor: "var(--color-line)" }} />
                  <Bar dataKey="value" name="valeur" fill="var(--color-primary)" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </figure>
        )}

        {hasContent && artifacts.sql && (
          <div>
            <p className="mb-1 text-xs text-muted">Requête SQL · {artifacts.sql.row_count.toLocaleString("fr-FR")} ligne(s)</p>
            <pre className="max-h-40 overflow-auto rounded-md bg-code-bg p-2.5 font-mono text-[11.5px] leading-relaxed whitespace-pre-wrap text-code-text">
              {artifacts.sql.query}
            </pre>
          </div>
        )}

        {hasContent &&
          artifacts.sources.map((group) => (
            <div key={group.origin}>
              <p className="mb-1 text-xs text-muted">{group.origin === "web" ? "Sources web" : "Sources documentaires"}</p>
              <ul className="space-y-1.5">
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
      </CardContent>
    </Card>
  );
}
