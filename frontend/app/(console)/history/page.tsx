"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/console/DataTable";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";

export default function HistoryPage() {
  const [conversations, setConversations] = useState<Record<string, unknown>[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<Record<string, unknown>[]>("/api/v1/conversations")
      .then(setConversations)
      .catch((err) => setError(err instanceof Error ? err.message : "Historique indisponible"));
  }, []);

  return (
    <main className="p-3">
      <Card>
        <CardHeader>
          <CardTitle>Conversations enregistrées</CardTitle>
        </CardHeader>
        {error && <p role="alert" className="m-3 rounded-md bg-ko-bg px-3 py-2 text-sm text-ko-text">{error}</p>}
        <DataTable rows={conversations} empty="Aucune conversation enregistrée." />
      </Card>
    </main>
  );
}
