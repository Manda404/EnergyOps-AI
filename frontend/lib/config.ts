import type { AgentNodeId, NodeId } from "./types";

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8002";

// "mock" replays scripted runs from /api/mock-stream, to work on the UI without the backend.
export const STREAM_SOURCE: "backend" | "mock" =
  process.env.NEXT_PUBLIC_STREAM_SOURCE === "mock" ? "mock" : "backend";

export const OPERATOR_NAME = process.env.NEXT_PUBLIC_OPERATOR_NAME ?? "Rostand Surel";

export const HEALTH_POLL_MS = 15_000;

// Single source of truth: keys are the LangGraph node names in backend/app/agents/graph.py.
export const NODES: Record<
  NodeId,
  { label: string; note: string; x: number; y: number; kind: "terminal" | "agent" }
> = {
  __start__: { label: "START", note: "", x: 0, y: 66, kind: "terminal" },
  supervisor: { label: "ROUTER", note: "choisit les agents", x: 148, y: 66, kind: "agent" },
  rag: { label: "RAG", note: "manuels, SOP, codes erreur", x: 324, y: 0, kind: "agent" },
  sql: { label: "SQL", note: "requêtes PostgreSQL lecture seule", x: 324, y: 66, kind: "agent" },
  web: { label: "WEB", note: "recherche web externe", x: 324, y: 132, kind: "agent" },
  analysis: { label: "ANALYSIS", note: "KPI et graphiques", x: 500, y: 66, kind: "agent" },
  synthesis: { label: "SYNTHÈSE", note: "rédige la réponse", x: 676, y: 66, kind: "agent" },
  __end__: { label: "END", note: "", x: 852, y: 66, kind: "terminal" },
};

export const AGENT_ORDER: AgentNodeId[] = ["supervisor", "rag", "sql", "analysis", "web", "synthesis"];

// Edges always drawn. Transitions the backend can take outside this set (e.g. rag -> sql)
// are added on the fly when a run actually goes through them.
export const BASE_EDGES: [NodeId, NodeId][] = [
  ["__start__", "supervisor"],
  ["supervisor", "rag"],
  ["supervisor", "sql"],
  ["supervisor", "web"],
  ["sql", "analysis"],
  ["rag", "synthesis"],
  ["analysis", "synthesis"],
  ["web", "synthesis"],
  ["synthesis", "__end__"],
];

export const ROUTE_AGENTS = ["rag", "sql", "web"] as const;

/** What the assistant can do, shown on the empty chat. */
export const CAPABILITIES = [
  { label: "Documents", text: "Procédures, manuels et codes erreur interrogés par RAG hybride (BM25 + vecteurs)." },
  { label: "Données SQL", text: "Stations, transactions, incidents, tickets SLA et interventions, en lecture seule." },
  { label: "Visualisation", text: "Résultats agrégés et mis en graphique directement sous la réponse." },
  { label: "Web", text: "Compléments externes via Tavily ou You.com quand l'information n'est pas en interne." },
];

// Taken from data/evaluation/agent_eval.csv: each one is known to route to its agent and hit real data.
export const QUICK_PROMPTS = [
  { label: "RAG documentaire", prompt: "Quelle est la procédure pour forcer le settlement d'un batch hors ligne ?" },
  { label: "SQL supervision", prompt: "Liste les sites sans heartbeat depuis plus de 15 minutes." },
  { label: "Analyse visuelle", prompt: "Montre le nombre d'incidents par station en France." },
  { label: "Recherche web", prompt: "Cherche sur internet les dernières actualités sur le paiement carburant en France." },
];

export const nodeLabel = (node: NodeId) => NODES[node].label;
