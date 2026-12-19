"use client";

import { RotateCcw, ThumbsDown, ThumbsUp } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Streamdown } from "streamdown";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { apiPost } from "@/lib/api";
import { CAPABILITIES, QUICK_PROMPTS, nodeLabel } from "@/lib/config";
import { type Message, useRunStore } from "@/lib/store";
import type { NodeId } from "@/lib/types";
import { cn, formatSeconds } from "@/lib/utils";

import { Complements } from "./Complements";
import { useAsk, useBlockedReason } from "./useAsk";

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

function AnswerCard({ message, position }: { message: Message; position: number }) {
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
        {!message.error && <ResolvedFeedback position={position} />}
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

type Rating = "positive" | "negative";

/** US-07: the operator says whether the answer solved the issue; it feeds the resolution rate. */
function ResolvedFeedback({ position }: { position: number }) {
  const conversationId = useRunStore((s) => s.conversationId);
  const [rating, setRating] = useState<Rating | null>(null);
  const [failed, setFailed] = useState(false);
  if (!conversationId) return null;

  async function rate(value: Rating) {
    setFailed(false);
    try {
      // The answer's position is stable whether the conversation is live or reopened from history.
      await apiPost("/api/v1/feedback", { conversation_id: conversationId, message_id: String(position), rating: value });
      setRating(value);
    } catch {
      setFailed(true);
    }
  }

  return (
    <div className="mt-2 flex items-center gap-2 text-sm text-muted">
      <span>Problème résolu ?</span>
      <Button variant={rating === "positive" ? "default" : "outline"} size="sm" aria-pressed={rating === "positive"} onClick={() => rate("positive")}>
        <ThumbsUp size={14} aria-hidden />
        Oui
      </Button>
      <Button variant={rating === "negative" ? "default" : "outline"} size="sm" aria-pressed={rating === "negative"} onClick={() => rate("negative")}>
        <ThumbsDown size={14} aria-hidden />
        Non
      </Button>
      {failed && <span role="alert" className="text-ko-text">Envoi impossible, réessayez.</span>}
    </div>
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
  const blocked = useBlockedReason();
  const disabled = running || !!blocked;
  return (
    <section className="mx-auto my-4 w-full max-w-5xl rounded-xl border border-dashed border-primary-border bg-surface p-6 sm:p-8">
      <h2 className="text-2xl font-bold text-text">Pilotez vos opérations stations avec des agents IA.</h2>
      <p className="mt-2 text-[15px] leading-relaxed text-muted">
        EnergyOps-AI transforme les questions métier en recherches documentaires, requêtes SQL contrôlées, analyses visuelles et veille web
        exploitable. Le routeur choisit les agents, et vous suivez le workflow en direct.
      </p>

      <div className="mt-6 grid gap-x-8 gap-y-5 sm:grid-cols-2">
        {CAPABILITIES.map((item) => (
          <div key={item.label} className="border-l-2 border-primary-border pl-4">
            <p className="font-mono text-xs font-semibold tracking-wider text-primary uppercase">{item.label}</p>
            <p className="mt-1 text-[15px] text-text">{item.text}</p>
          </div>
        ))}
      </div>

      <div className="mt-7 border-t border-line pt-6">
        <p className="font-mono text-xs font-semibold tracking-wider text-muted uppercase">Prompts rapides</p>
        <p className="mt-1 text-sm text-muted">Choisissez un scénario pour tester un agent précis.</p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {QUICK_PROMPTS.map((item) => (
            <button
              key={item.label}
              type="button"
              disabled={disabled}
              onClick={() => void ask(item.prompt)}
              className="flex min-h-[88px] flex-col items-start gap-2 rounded-lg border border-line bg-panel p-4 text-left transition-colors hover:border-primary-border hover:bg-primary-tint disabled:cursor-not-allowed disabled:opacity-50"
            >
              <span className="font-mono text-[11px] font-semibold tracking-wider text-primary uppercase">{item.label}</span>
              <span className="text-[15px] font-semibold text-text">{item.prompt}</span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}

export function ChatThread() {
  const messages = useRunStore((s) => s.messages);
  const live = useRunStore((s) => s.status === "running" && !s.replaying);
  const answer = useRunStore((s) => s.answer);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Keep the welcome block at the top: only follow the thread once it has content.
    if (messages.length || live) end.current?.scrollIntoView({ block: "end" });
  }, [messages.length, answer, live]);

  return (
    <div className="min-h-0 flex-1 overflow-y-auto" role="log" aria-label="Conversation">
      {messages.length === 0 && !live ? (
        <EmptyState />
      ) : (
        <div className="flex flex-col gap-3 py-3">
          {messages.map((message, index) =>
            message.role === "user" ? (
              <p key={message.id} className={cn("max-w-[80%] self-end rounded-lg bg-primary-light px-4 py-2.5 text-[15px] text-primary-dark")}>
                {message.content}
              </p>
            ) : (
              <AnswerCard key={message.id} message={message} position={index} />
            ),
          )}
          {live && <LiveAnswer />}
        </div>
      )}
      <div ref={end} />
    </div>
  );
}
