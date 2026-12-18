"use client";

import { MessageSquare, SquarePen } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { useRunStore } from "@/lib/store";

type StoredMessage = { role: "user" | "assistant"; content: string; timestamp?: string };
type Conversation = { conversation_id: string; updated_at?: string; messages?: StoredMessage[] };

const lastActivity = (c: Conversation) => c.updated_at ?? c.messages?.at(-1)?.timestamp ?? "";

function formatDate(iso: string) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? ""
    : date.toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
}

export default function HistoryPage() {
  const router = useRouter();
  const openConversation = useRunStore((s) => s.openConversation);
  const currentId = useRunStore((s) => s.conversationId);
  const running = useRunStore((s) => s.status === "running");
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<Conversation[]>("/api/v1/conversations")
      .then((rows) => setConversations([...rows].sort((a, b) => lastActivity(b).localeCompare(lastActivity(a)))))
      .catch((err) => setError(err instanceof Error ? err.message : "Historique indisponible"));
  }, []);

  function open(id: string | null, messages: StoredMessage[] = []) {
    openConversation(id, messages);
    router.push("/chat");
  }

  return (
    <main className="p-3">
      <Card>
        <CardHeader className="flex items-center justify-between gap-2">
          <CardTitle>Conversations enregistrées</CardTitle>
          <Button size="sm" disabled={running} onClick={() => open(null)}>
            <SquarePen size={14} aria-hidden />
            Nouvelle conversation
          </Button>
        </CardHeader>
        {error && <p role="alert" className="m-3 rounded-md bg-ko-bg px-3 py-2 text-sm text-ko-text">{error}</p>}
        {conversations?.length === 0 && <p className="p-4 text-sm text-muted">Aucune conversation enregistrée.</p>}
        <ul className="divide-y divide-line">
          {conversations?.map((c) => {
            const messages = c.messages ?? [];
            const title = messages.find((m) => m.role === "user")?.content ?? "Conversation sans question";
            const current = c.conversation_id === currentId;
            return (
              <li key={c.conversation_id}>
                <button
                  type="button"
                  disabled={running}
                  onClick={() => open(c.conversation_id, messages)}
                  className="flex min-h-[52px] w-full items-center gap-3 px-4 py-2 text-left hover:bg-primary-tint disabled:opacity-50"
                >
                  <MessageSquare size={16} aria-hidden className="shrink-0 text-primary" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium text-text">{title}</span>
                    <span className="font-mono text-xs text-muted">
                      {messages.length} message(s) · {formatDate(lastActivity(c))}
                      {current && " · en cours"}
                    </span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </Card>
    </main>
  );
}
