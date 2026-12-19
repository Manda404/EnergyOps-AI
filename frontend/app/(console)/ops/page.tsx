"use client";

import { Play } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { DataTable } from "@/components/console/DataTable";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet, apiPost } from "@/lib/api";
import { toChartRows } from "@/lib/chart";
import type { ChatResponse } from "@/lib/types";

const QUESTION = "Compare le taux de refus Visa et Mastercard.";

type Metrics = { requests: number; errors: number; resolved: number; unresolved: number; resolution_rate: number | null };

export default function OpsPage() {
  const [result, setResult] = useState<ChatResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [usage, setUsage] = useState<Metrics | null>(null);

  useEffect(() => {
    apiGet<Metrics>("/api/v1/metrics").then(setUsage, () => setUsage(null));
  }, []);

  // Runs the full agent graph (and the LLM), so it starts on demand rather than on every visit.
  async function run() {
    setBusy(true);
    setError(null);
    try {
      setResult(await apiPost<ChatResponse>("/api/v1/chat", { message: QUESTION }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analyse impossible");
    } finally {
      setBusy(false);
    }
  }

  const rows = result?.analysis_results?.rows ?? [];
  const chartRows = toChartRows(result?.analysis_results);
  const metrics = [
    ["Agents activés", result ? String(result.selected_agents.length) : "—"],
    ["Latence API", result ? `${result.latency_ms.toLocaleString("fr-FR")} ms` : "—"],
    ["Lignes analysées", result ? String(rows.length) : "—"],
  ];

  const rated = usage ? usage.resolved + usage.unresolved : 0;
  const resolution = [
    ["Requêtes traitées", usage ? String(usage.requests) : "—"],
    ["Réponses évaluées", usage ? String(rated) : "—"],
    ["Résolues par EnergyOps-AI", usage ? String(usage.resolved) : "—"],
    ["Taux de résolution", usage?.resolution_rate != null ? `${usage.resolution_rate.toLocaleString("fr-FR")} %` : "—"],
  ];

  return (
    <main className="space-y-3 p-3">
      <section aria-labelledby="resolution-title">
        <h2 id="resolution-title" className="mb-2 font-mono text-xs font-semibold tracking-wider text-primary">
          RÉSOLUTION DES REQUÊTES
        </h2>
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {resolution.map(([label, value]) => (
            <Card key={label} className="px-4 py-3">
              <dt className="text-xs text-muted">{label}</dt>
              <dd className="font-mono text-2xl font-semibold">{value}</dd>
            </Card>
          ))}
        </dl>
        <p className="mt-1 text-xs text-muted">Une réponse compte comme résolue quand l&apos;opérateur clique « Oui » sous « Problème résolu ? ».</p>
      </section>
      <Card>
        <CardContent className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm">
            Analyse de référence : <strong>{QUESTION}</strong>
          </p>
          <Button onClick={run} disabled={busy}>
            <Play size={16} aria-hidden />
            {busy ? "Analyse en cours…" : "Lancer l'analyse"}
          </Button>
        </CardContent>
      </Card>
      {error && <p role="alert" className="rounded-md bg-ko-bg px-3 py-2 text-sm text-ko-text">{error}</p>}
      <dl className="grid gap-3 sm:grid-cols-3">
        {metrics.map(([label, value]) => (
          <Card key={label} className="px-4 py-3">
            <dt className="text-xs text-muted">{label}</dt>
            <dd className="font-mono text-2xl font-semibold">{value}</dd>
          </Card>
        ))}
      </dl>
      <div className="grid gap-3 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Analyse opérationnelle</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {chartRows.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartRows}>
                  <CartesianGrid vertical={false} stroke="var(--color-grid)" />
                  <XAxis dataKey="name" tick={{ fill: "var(--color-muted)", fontSize: 11 }} />
                  <YAxis tick={{ fill: "var(--color-muted)", fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="value" name="valeur" fill="var(--color-primary)" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-muted">Lancez l&apos;analyse pour afficher le graphique.</p>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Résultats</CardTitle>
          </CardHeader>
          <DataTable rows={rows} />
        </Card>
      </div>
    </main>
  );
}
