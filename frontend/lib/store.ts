"use client";

import { create } from "zustand";

import { NODES, ROUTE_AGENTS, nodeLabel } from "./config";
import type { AgentNodeId, ChartArtifact, Health, NodeId, RunEvent, Source, SqlArtifact } from "./types";
import { formatScore, formatSeconds } from "./utils";

export type NodeStatus = "idle" | "running" | "done" | "error" | "skipped";
export type LogLevel = "INFO" | "ROUTE" | "OK" | "WARN";
export type ServiceState = "ok" | "down" | "unknown";
export const SERVICES = ["api", "postgres", "elasticsearch", "langgraph"] as const;
export type Service = (typeof SERVICES)[number];

export type NodeStat = {
  status: NodeStatus;
  startTs?: number;
  /** Client clock when node_start arrived: drives the live ms counter without server clock skew. */
  seenAt?: number;
  durationMs?: number | null;
  tokens?: number | null;
  summary?: string | null;
  input?: string | null;
  output?: string | null;
};

export type LogLine = { id: number; ts: number; level: LogLevel; message: string };

export type Message = {
  id: number;
  role: "user" | "assistant";
  content: string;
  events?: RunEvent[];
  path?: NodeId[];
  totalMs?: number;
  error?: string | null;
  artifacts?: Artifacts;
};

export type Artifacts = { sql?: SqlArtifact; chart?: ChartArtifact; sources: { origin: "rag" | "web"; items: Source[] }[] };
type Route = { intent: string; agents: AgentNodeId[]; scores?: Partial<Record<"rag" | "sql" | "web", number>> | null };

type RunSlice = {
  /** Increments on every run or replay, so views can reset per run. */
  runId: number;
  status: "idle" | "running" | "done" | "error";
  replaying: boolean;
  question: string | null;
  visited: NodeId[];
  route: Route | null;
  nodeStats: Partial<Record<NodeId, NodeStat>>;
  answer: string;
  artifacts: Artifacts;
  totalMs: number | null;
  events: RunEvent[];
};

type State = RunSlice & {
  log: LogLine[];
  messages: Message[];
  conversationId: string | null;
  session: { questions: number; totalMs: number; tokens: number | null; routes: Record<"rag" | "sql" | "web", number> };
  health: Record<Service, ServiceState> | null;
  startRun: (question: string) => void;
  apply: (event: RunEvent) => void;
  replay: (messageId: number) => void;
  setHealth: (health: Health | null) => void;
  /** Switch the chat to a conversation: `null` + `[]` starts a new one. */
  openConversation: (id: string | null, messages: Pick<Message, "role" | "content">[]) => void;
};

const emptyRun = (runId = 0): RunSlice => ({
  runId,
  status: "idle",
  replaying: false,
  question: null,
  visited: [],
  route: null,
  nodeStats: {},
  answer: "",
  artifacts: { sources: [] },
  totalMs: null,
  events: [],
});

let logId = 0;
let runCounter = 0;
let messageId = 0;
let replayTimers: number[] = [];
const MAX_LOG = 200;

function line(level: LogLevel, message: string, ts = Date.now()): LogLine {
  logId += 1;
  return { id: logId, ts, level, message };
}

export const useRunStore = create<State>()((set, get) => {
  const log = (level: LogLevel, message: string, ts?: number) =>
    set((s) => ({ log: [...s.log, line(level, message, ts)].slice(-MAX_LOG) }));

  function finish(event: Extract<RunEvent, { type: "done" | "error" }>) {
    const s = get();
    const failed = event.type === "error";
    if (failed) log("WARN", `Run en échec : ${event.message}`, event.ts);
    else log("OK", `Run terminé en ${formatSeconds(event.total_ms)}.`, event.ts);
    const totalMs = failed ? null : event.total_ms;
    if (s.replaying) {
      set({ status: failed ? "error" : "done", totalMs, replaying: false });
      return;
    }
    const knownTokens = Object.values(s.nodeStats)
      .map((stat) => stat?.tokens)
      .filter((t): t is number => typeof t === "number");
    const routes = { ...s.session.routes };
    for (const agent of ROUTE_AGENTS) if (s.route?.agents.includes(agent)) routes[agent] += 1;
    messageId += 1;
    set({
      status: failed ? "error" : "done",
      totalMs,
      conversationId: (event.type === "done" && event.conversation_id) || s.conversationId,
      messages: [
        ...s.messages,
        {
          id: messageId,
          role: "assistant",
          content: s.answer,
          events: s.events,
          path: s.visited,
          totalMs: totalMs ?? undefined,
          error: failed ? event.message : null,
          artifacts: s.artifacts,
        },
      ],
      session: {
        questions: s.session.questions + 1,
        totalMs: s.session.totalMs + (totalMs ?? 0),
        tokens: knownTokens.length ? (s.session.tokens ?? 0) + knownTokens.reduce((a, b) => a + b, 0) : s.session.tokens,
        routes,
      },
    });
  }

  function apply(event: RunEvent) {
    set((s) => ({ events: [...s.events, event] }));
    switch (event.type) {
      case "run_start":
        if (event.conversation_id) set({ conversationId: event.conversation_id });
        return;
      case "node_start": {
        set((s) => ({
          visited: [...s.visited, event.node],
          nodeStats: { ...s.nodeStats, [event.node]: { status: "running", startTs: event.ts, seenAt: Date.now(), input: event.input_preview } },
        }));
        if (NODES[event.node].kind === "agent") log("INFO", `${nodeLabel(event.node)} en cours`, event.ts);
        return;
      }
      case "node_end": {
        const failed = event.status === "error";
        set((s) => ({
          nodeStats: {
            ...s.nodeStats,
            [event.node]: {
              ...s.nodeStats[event.node],
              status: failed ? "error" : "done",
              durationMs: event.duration_ms,
              tokens: event.tokens,
              summary: event.summary,
              output: event.output_preview,
            },
          },
        }));
        if (NODES[event.node].kind === "agent" && event.node !== "supervisor") {
          const ms = event.duration_ms == null ? "" : ` (${event.duration_ms.toLocaleString("fr-FR")} ms)`;
          const label = nodeLabel(event.node).toLowerCase();
          log(failed ? "WARN" : "OK", `${label} : ${event.summary ?? (failed ? "erreur" : "terminé")}${ms}`, event.ts);
        }
        return;
      }
      case "route": {
        const score = event.scores?.[event.intent as "rag" | "sql" | "web"];
        log("ROUTE", `intent = ${event.intent}${score == null ? "" : ` (score ${formatScore(score)})`} → ${event.agents.join(", ") || "synthèse"}`, event.ts);
        set((s) => {
          const nodeStats = { ...s.nodeStats };
          for (const agent of ["rag", "sql", "analysis", "web"] as const) {
            if (!event.agents.includes(agent)) nodeStats[agent] = { status: "skipped" };
          }
          return { route: { intent: event.intent, agents: event.agents, scores: event.scores }, nodeStats };
        });
        return;
      }
      case "token":
        set((s) => ({ answer: s.answer + event.text }));
        return;
      case "artifact":
        set((s) => {
          if (event.kind === "sql") return { artifacts: { ...s.artifacts, sql: event.data } };
          if (event.kind === "chart") return { artifacts: { ...s.artifacts, chart: event.data } };
          return { artifacts: { ...s.artifacts, sources: [...s.artifacts.sources, event.data] } };
        });
        return;
      case "warn":
        log("WARN", event.message, event.ts);
        return;
      case "done":
      case "error":
        finish(event);
        return;
    }
  }

  function clearReplay() {
    replayTimers.forEach((t) => window.clearTimeout(t));
    replayTimers = [];
  }

  return {
    ...emptyRun(),
    log: [],
    messages: [],
    conversationId: null,
    session: { questions: 0, totalMs: 0, tokens: null, routes: { rag: 0, sql: 0, web: 0 } },
    health: null,

    startRun(question) {
      clearReplay();
      messageId += 1;
      set((s) => ({
        ...emptyRun(++runCounter),
        status: "running",
        question,
        messages: [...s.messages, { id: messageId, role: "user", content: question }],
      }));
      log("INFO", `Question reçue : « ${question.slice(0, 80)}${question.length > 80 ? "…" : ""} »`);
    },

    apply,

    openConversation(id, history) {
      if (get().status === "running") return;
      clearReplay();
      set({
        ...emptyRun(++runCounter),
        conversationId: id,
        messages: history.map((m) => ({ id: ++messageId, role: m.role, content: m.content })),
      });
      log("INFO", id ? `Conversation ${id.slice(0, 8)} rouverte` : "Nouvelle conversation");
    },

    replay(id) {
      const message = get().messages.find((m) => m.id === id);
      if (!message?.events?.length || get().status === "running") return;
      clearReplay();
      set({ ...emptyRun(++runCounter), status: "running", replaying: true });
      log("INFO", "Rejeu du routage enregistré");
      // Keep the recorded rhythm, but cap long gaps so a 30 s LLM call replays in about a second.
      let delay = 0;
      let previousTs: number | null = null;
      for (const event of message.events) {
        const ts = "ts" in event ? event.ts : null;
        delay += ts != null && previousTs != null ? Math.min(Math.max(ts - previousTs, 0), 1200) : 12;
        if (ts != null) previousTs = ts;
        replayTimers.push(window.setTimeout(() => apply(event), delay));
      }
    },

    setHealth(health) {
      const next: Record<Service, ServiceState> = health
        ? {
            api: health.status === "ok" ? "ok" : "down",
            postgres: health.database === "ok" ? "ok" : "down",
            elasticsearch: !health.elasticsearch ? "unknown" : health.elasticsearch === "ok" ? "ok" : "down",
            langgraph: !health.langgraph ? "unknown" : health.langgraph === "ok" ? "ok" : "down",
          }
        : { api: "down", postgres: "unknown", elasticsearch: "unknown", langgraph: "unknown" };
      const previous = get().health;
      for (const service of SERVICES) {
        const was = previous?.[service];
        if (next[service] === "down" && was !== "down") log("WARN", `${service} indisponible (down)`);
        if (next[service] === "ok" && was === "down") log("OK", `${service} rétabli`);
      }
      set({ health: next });
    },
  };
});

/** Why a question may not be sent now, or null when every service reports ok. */
export function blockedReason(health: Record<Service, ServiceState> | null): string | null {
  if (!health) return "Vérification des services en cours…";
  const failing = SERVICES.filter((service) => health[service] !== "ok");
  if (!failing.length) return null;
  return `Envoi bloqué : ${failing.map((s) => `${s} (${health[s] === "down" ? "down" : "inconnu"})`).join(", ")}. Corrigez ces services (panneau STATUS) avant de lancer une requête.`;
}

export const isDegraded = (health: Record<Service, ServiceState> | null) =>
  !!health && SERVICES.some((service) => health[service] === "down");
