"use client";

import { RotateCcw } from "lucide-react";
import { useEffect, useRef } from "react";
import { Streamdown } from "streamdown";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { QUICK_PROMPTS, nodeLabel } from "@/lib/config";
import { type Message, useRunStore } from "@/lib/store";
import type { NodeId } from "@/lib/types";
import { cn, formatSeconds } from "@/lib/utils";

import { Complements } from "./Complements";
import { useAsk } from "./useAsk";

const ANSWER_STYLES =
  "text-[15px] leading-relaxed [&_a]:text-primary [&_a]:underline [&_li]:my-0.5 [&_ol]:my-2 [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:my-2 [&_strong]:font-semibold [&_ul]:my-2 [&_ul]:list-disc [&_ul]:pl-5";

function PathFooter({ path, totalMs, children }: { path: NodeId[]; totalMs?: number | null; children?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line px-4 py-2">
      <p className="font-mono text-xs text-muted">
        {path.map(nodeLabel).join(" → ")}
        {totalMs != null && ` · ${formatSeconds(totalMs)}`}
      </p>
      {children}
    </div>
  );
}

function AnswerCard({ message }: { message: Message }) {
  const replay = useRunStore((s) => s.replay);
  const busy = useRunStore((s) => s.status === "running");
  const warnings = (message.events ?? []).flatMap((event) => (event.type === "warn" ? [event.message] : []));
  return (
    <Card className="max-w-[92%] self-start">
      <div className="px-4 pt-3 pb-1">
        <p className="mb-1 font-mono text-[11px] font-semibold tracking-wider text-primary">ENERGYOPS-AI</p>
        {message.content ? <Streamdown mode="static" className={ANSWER_STYLES}>{message.content}</Streamdown> : null}
        {message.error && (
          <p role="alert" className="my-2 rounded-md border border-ko bg-ko-bg px-3 py-2 text-sm text-ko-text">
            Le run a échoué : {message.error}
          </p>
        )}
        {warnings.length > 0 && (
          <details className="my-2 rounded-md border border-run bg-run-bg px-3 py-2 text-sm text-run-text">
            <summary className="cursor-pointer font-medium">Réponse partielle : {warnings.length} diagnostic(s)</summary>
            <ul className="mt-1 list-disc pl-5">
              {warnings.map((warning, i) => (
                <li key={i}>{warning}</li>
              ))}
            </ul>
          </details>
        )}
        {message.artifacts && <Complements artifacts={message.artifacts} />}
      </div>
      {/* Answers reloaded from history carry no recorded events: nothing to show or replay. */}
      {message.events?.length ? (
        <PathFooter path={message.path ?? []} totalMs={message.totalMs}>
          <Button variant="outline" size="sm" disabled={busy} onClick={() => replay(message.id)}>
            <RotateCcw size={14} aria-hidden />
            Rejouer le routage
          </Button>
        </PathFooter>
      ) : null}
    </Card>
  );
}

function LiveAnswer() {
  const answer = useRunStore((s) => s.answer);
  const visited = useRunStore((s) => s.visited);
  const nodeStats = useRunStore((s) => s.nodeStats);
  const current = [...visited].reverse().find((node) => nodeStats[node]?.status === "running");
  return (
    <Card className="max-w-[92%] self-start" aria-busy>
      <div className="px-4 pt-3 pb-2">
        <p className="mb-1 flex items-center gap-2 font-mono text-[11px] font-semibold tracking-wider text-run-text">
          <span aria-hidden className="size-2 animate-blink-slow rounded-full bg-run" />
          {current && current !== "__start__" ? `${nodeLabel(current)} travaille…` : "Routage en cours…"}
        </p>
        {answer && <Streamdown isAnimating className={ANSWER_STYLES}>{answer}</Streamdown>}
      </div>
      <PathFooter path={visited} />
    </Card>
  );
}

function EmptyState() {
  const ask = useAsk();
  const running = useRunStore((s) => s.status === "running");
  return (
    <Card className="mx-auto mt-6 w-full max-w-2xl p-5">
      <p className="text-lg font-semibold">Pilotez vos opérations stations avec des agents IA.</p>
      <p className="mt-1 text-sm text-muted">
        Une question en langage courant : le routeur choisit les agents (documentation, données SQL, analyse, web) et vous voyez le workflow
        s&apos;exécuter en direct.
      </p>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        {QUICK_PROMPTS.map((item) => (
          <button
            key={item.label}
            type="button"
            disabled={running}
            onClick={() => void ask(item.prompt)}
            className="flex min-h-9 flex-col items-start gap-1 rounded-md border border-line bg-panel p-3 text-left hover:border-primary-border hover:bg-primary-tint disabled:opacity-50"
          >
            <span className="font-mono text-[11px] font-semibold tracking-wider text-primary uppercase">{item.label}</span>
            <span className="text-sm">{item.prompt}</span>
          </button>
        ))}
      </div>
    </Card>
  );
}

export function ChatThread() {
  const messages = useRunStore((s) => s.messages);
  const live = useRunStore((s) => s.status === "running" && !s.replaying);
  const answer = useRunStore((s) => s.answer);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages.length, answer, live]);

  return (
    <div className="min-h-0 flex-1 overflow-y-auto" role="log" aria-label="Conversation">
      {messages.length === 0 && !live ? (
        <EmptyState />
      ) : (
        <div className="flex flex-col gap-3 py-3">
          {messages.map((message) =>
            message.role === "user" ? (
              <p key={message.id} className={cn("max-w-[80%] self-end rounded-lg bg-primary-light px-4 py-2.5 text-[15px] text-primary-dark")}>
                {message.content}
              </p>
            ) : (
              <AnswerCard key={message.id} message={message} />
            ),
          )}
          {live && <LiveAnswer />}
        </div>
      )}
      <div ref={end} />
    </div>
  );
}
