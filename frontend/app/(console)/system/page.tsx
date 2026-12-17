"use client";

import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DataTable } from "@/components/console/DataTable";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Health } from "@/lib/types";

type Metrics = { requests: number; errors: number; agent_routes: Record<string, number>; avg_latency_ms?: number; recent_events?: Record<string, unknown>[] };

export default function SystemPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [h, m] = await Promise.all([apiGet<Health>("/health"), apiGet<Metrics>("/api/v1/metrics")]);
      setHealth(h);
      setMetrics(m);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "API indisponible");
    }
  }, []);

  useEffect(() => {
    Promise.all([apiGet<Health>("/health"), apiGet<Metrics>("/api/v1/metrics")])
      .then(([h, m]) => {
        setHealth(h);
        setMetrics(m);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "API indisponible"));
  }, []);

  const tiles = [
    ["Requêtes", metrics?.requests],
    ["Erreurs", metrics?.errors],
    ["Latence moyenne", metrics?.avg_latency_ms != null ? `${Math.round(metrics.avg_latency_ms).toLocaleString("fr-FR")} ms` : undefined],
  ];

  return (
    <main className="space-y-3 p-3">
      {error && <p role="alert" className="rounded-md bg-ko-bg px-3 py-2 text-sm text-ko-text">{error}</p>}
      <div className="grid gap-3 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Santé système</CardTitle>
            <Button variant="outline" size="sm" onClick={refresh}>
              <RefreshCw size={14} aria-hidden />
              Rafraîchir
            </Button>
          </CardHeader>
          <DataTable rows={health ? Object.entries(health).map(([service, etat]) => ({ service, etat })) : []} empty="Vérification…" />
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Routage agentique</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <dl className="grid grid-cols-3 gap-2">
              {tiles.map(([label, value]) => (
                <div key={String(label)} className="rounded-md border border-line px-3 py-2">
                  <dt className="text-xs text-muted">{label}</dt>
                  <dd className="font-mono text-xl font-semibold">{value ?? "—"}</dd>
                </div>
              ))}
            </dl>
            <DataTable rows={Object.entries(metrics?.agent_routes ?? {}).map(([agent, appels]) => ({ agent, appels }))} empty="Aucun appel enregistré." />
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Événements récents</CardTitle>
        </CardHeader>
        <DataTable rows={metrics?.recent_events ?? []} empty="Aucun événement récent." />
      </Card>
    </main>
  );
}
