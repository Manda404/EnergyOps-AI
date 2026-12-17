"use client";

import { Upload } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DataTable } from "@/components/console/DataTable";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiGet } from "@/lib/api";
import { API_BASE } from "@/lib/config";

type DocumentInfo = { document_id: string; filename: string; title?: string | null; chunks: number; status: string };

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setDocuments(await apiGet<DocumentInfo[]>("/api/v1/documents"));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger les documents");
    }
  }, []);

  useEffect(() => {
    apiGet<DocumentInfo[]>("/api/v1/documents")
      .then(setDocuments)
      .catch((err) => setError(err instanceof Error ? err.message : "Impossible de charger les documents"));
  }, []);

  async function upload() {
    if (!file) return;
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    try {
      const response = await fetch(`${API_BASE}/api/v1/documents/upload`, { method: "POST", body: form });
      if (!response.ok) throw new Error(await response.text());
      setFile(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Indexation impossible");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="grid gap-3 p-3 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Card>
        <CardHeader>
          <CardTitle>Documents indexés</CardTitle>
          <span className="font-mono text-xs text-muted">{documents.length}</span>
        </CardHeader>
        {error && <p role="alert" className="m-3 rounded-md bg-ko-bg px-3 py-2 text-sm text-ko-text">{error}</p>}
        <DataTable rows={documents.map(({ filename, title, chunks, status }) => ({ fichier: filename, titre: title, chunks, statut: status }))} />
      </Card>
      <Card className="self-start">
        <CardHeader>
          <CardTitle>Ajouter une source</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <label htmlFor="document" className="text-sm text-muted">PDF ou texte, 10 Mo maximum</label>
          <Input id="document" type="file" accept=".pdf,.txt" onChange={(event) => setFile(event.target.files?.[0] ?? null)} className="h-auto py-2" />
          <Button onClick={upload} disabled={!file || busy} className="w-full">
            <Upload size={16} aria-hidden />
            {busy ? "Indexation…" : "Indexer"}
          </Button>
        </CardContent>
      </Card>
    </main>
  );
}
