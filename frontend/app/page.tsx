"use client";

import {
  Activity,
  Bot,
  Database,
  FileText,
  Gauge,
  MessageSquareText,
  Send,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

type View = "chat" | "knowledge" | "dashboard" | "conversations" | "status";
type Role = "user" | "assistant";

type Citation = {
  document: string;
  page?: number | null;
  excerpt: string;
  source?: string | null;
};

type ChatResponse = {
  conversation_id: string;
  intent: string;
  selected_agents: string[];
  answer: string;
  citations: Citation[];
  sql_query?: string | null;
  sql_results: Record<string, unknown>[];
  analysis_results?: {
    summary?: string;
    rows?: Record<string, unknown>[];
    columns?: string[];
  } | null;
  errors: string[];
  latency_ms: number;
};

type Message = {
  role: Role;
  content: string;
  result?: ChatResponse;
};

type DocumentInfo = {
  document_id: string;
  filename: string;
  title?: string | null;
  chunks: number;
  status: string;
};

type Health = {
  status: string;
  database: string;
};

type Metrics = {
  requests: number;
  errors: number;
  agent_routes: Record<string, number>;
};

const navItems = [
  { id: "chat" as const, label: "Chat", icon: MessageSquareText },
  { id: "knowledge" as const, label: "Knowledge Base", icon: FileText },
  { id: "dashboard" as const, label: "Operations", icon: Gauge },
  { id: "conversations" as const, label: "Conversations", icon: Bot },
  { id: "status" as const, label: "System Status", icon: Activity },
];

const quickPrompts = [
  "Que signifie le code RC-51 ?",
  "Quelles stations n'ont envoyé aucun heartbeat depuis 15 minutes ?",
  "Compare le taux de refus Visa et Mastercard.",
  "La station 405 a beaucoup de transactions refusées. Analyse le problème.",
];

async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export default function Home() {
  const [view, setView] = useState<View>("chat");
  const [health, setHealth] = useState<Health | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);

  useEffect(() => {
    void refreshSystem();
  }, []);

  async function refreshSystem() {
    try {
      const [healthResult, metricsResult] = await Promise.all([
        apiGet<Health>("/health"),
        apiGet<Metrics>("/api/v1/metrics"),
      ]);
      setHealth(healthResult);
      setMetrics(metricsResult);
    } catch {
      setHealth({ status: "unavailable", database: "unavailable" });
    }
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={22} />
          </div>
          <div>
            <h1>EnergyOps AI</h1>
            <p>Technical support command center</p>
          </div>
        </div>

        <nav className="nav" aria-label="Navigation principale">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                className={view === item.id ? "active" : ""}
                key={item.id}
                onClick={() => setView(item.id)}
                type="button"
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <strong>Local-first architecture</strong>
          <p>FastAPI, LangGraph, PostgreSQL, MongoDB and local RAG components.</p>
        </div>
      </aside>

      <section className="content">
        <Header view={view} health={health} />
        {view === "chat" && <ChatView onSystemRefresh={refreshSystem} />}
        {view === "knowledge" && <KnowledgeView />}
        {view === "dashboard" && <DashboardView />}
        {view === "conversations" && <ConversationsView />}
        {view === "status" && (
          <StatusView health={health} metrics={metrics} onRefresh={refreshSystem} />
        )}
      </section>
    </main>
  );
}

function Header({ view, health }: { view: View; health: Health | null }) {
  const copy = {
    chat: ["Assistant multi-agent", "Interrogez les procédures, données SQL et analyses."],
    knowledge: ["Base documentaire", "Indexez les manuels, SOP et codes d'erreur."],
    dashboard: ["Operations dashboard", "Suivez volumes, refus, incidents et signaux terrain."],
    conversations: ["Historique", "Inspectez les conversations et feedbacks enregistrés."],
    status: ["Observabilité", "Contrôlez santé API, base de données et routage agentique."],
  } satisfies Record<View, [string, string]>;

  return (
    <div className="topbar">
      <div>
        <p className="eyebrow">EnergyOps AI</p>
        <h2>{copy[view][0]}</h2>
        <p>{copy[view][1]}</p>
      </div>
      <span className="status-pill">
        <span className="dot" />
        API {health?.status ?? "checking"} · DB {health?.database ?? "checking"}
      </span>
    </div>
  );
}

function ChatView({ onSystemRefresh }: { onSystemRefresh: () => Promise<void> }) {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function sendMessage(message: string) {
    if (!message.trim()) return;
    setLoading(true);
    setError(null);
    setMessages((current) => [...current, { role: "user", content: message }]);
    setInput("");
    try {
      const result = await apiPost<ChatResponse>("/api/v1/chat", {
        message,
        conversation_id: conversationId,
      });
      setConversationId(result.conversation_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", content: result.answer, result },
      ]);
      await onSystemRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur inconnue");
    } finally {
      setLoading(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendMessage(input);
  }

  const lastResult = [...messages].reverse().find((message) => message.result)?.result;

  return (
    <div className="grid two">
      <section className="panel chat-window">
        <div className="messages">
          {messages.length === 0 && (
            <div className="empty">
              Posez une question sur un code d&apos;erreur, une station ou une tendance.
            </div>
          )}
          {messages.map((message, index) => (
            <div className={`message ${message.role}`} key={`${message.role}-${index}`}>
              {message.content}
            </div>
          ))}
          {loading && <div className="message assistant">Analyse multi-agent en cours...</div>}
        </div>
        <form className="composer" onSubmit={submit}>
          <textarea
            aria-label="Message"
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ex: Que signifie le code RC-51 ?"
            value={input}
          />
          <button className="icon-button" title="Envoyer" type="submit">
            <Send size={18} />
          </button>
        </form>
      </section>

      <aside className="grid">
        {error && <div className="error">{error}</div>}
        <section className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Routage</h3>
            <Bot size={18} />
          </div>
          <div className="panel-body">
            {lastResult ? (
              <div className="tag-row">
                <span className="tag">{lastResult.intent}</span>
                {lastResult.selected_agents.map((agent) => (
                  <span className="tag" key={agent}>
                    {agent}
                  </span>
                ))}
              </div>
            ) : (
              <p className="empty">Aucun routage exécuté.</p>
            )}
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Prompts rapides</h3>
          </div>
          <div className="panel-body">
            <ul className="agent-list">
              {quickPrompts.map((prompt) => (
                <li key={prompt}>
                  <button
                    className="secondary-button"
                    disabled={loading}
                    onClick={() => sendMessage(prompt)}
                    type="button"
                  >
                    {prompt}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <Sources result={lastResult} />
      </aside>
    </div>
  );
}

function Sources({ result }: { result?: ChatResponse }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h3 className="panel-title">Sources</h3>
        <FileText size={18} />
      </div>
      <div className="panel-body">
        {result?.citations?.length ? (
          <ul className="source-list">
            {result.citations.map((citation, index) => (
              <li key={`${citation.document}-${index}`}>
                <strong>{citation.document}</strong>
                <p>Page {citation.page ?? "-"} · {citation.excerpt}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">Aucune citation pour le moment.</p>
        )}
      </div>
    </section>
  );
}

function KnowledgeView() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void loadDocuments();
  }, []);

  async function loadDocuments() {
    try {
      setDocuments(await apiGet<DocumentInfo[]>("/api/v1/documents"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger les documents");
    }
  }

  async function uploadDocument() {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    const response = await fetch(`${API_BASE}/api/v1/documents/upload`, {
      method: "POST",
      body: form,
    });
    if (!response.ok) {
      setError(await response.text());
      return;
    }
    setFile(null);
    await loadDocuments();
  }

  return (
    <div className="grid two">
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Documents indexés</h3>
          <FileText size={18} />
        </div>
        <div className="panel-body table-wrap">
          {error && <p className="error">{error}</p>}
          <DataTable rows={documents} />
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Ajouter une source</h3>
          <Upload size={18} />
        </div>
        <div className="panel-body">
          <div className="upload">
            <input
              className="input"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              type="file"
              accept=".pdf,.txt"
            />
            <button className="primary-button" disabled={!file} onClick={uploadDocument}>
              <Upload size={16} />
              Indexer
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

function DashboardView() {
  const [result, setResult] = useState<ChatResponse | null>(null);

  useEffect(() => {
    void apiPost<ChatResponse>("/api/v1/chat", {
      message: "Compare le taux de refus Visa et Mastercard.",
    }).then(setResult);
  }, []);

  const rows = useMemo(() => result?.analysis_results?.rows ?? [], [result]);
  const chartRows = rows.map((row) => ({
    name: String(row.payment_scheme ?? row.response_code ?? row.station_id ?? "item"),
    value: Number(row.decline_rate_pct ?? row.occurrences ?? row.transactions ?? 0),
  }));

  return (
    <div className="grid">
      <div className="grid three">
        <Metric label="Agents activés" value={result?.selected_agents.length ?? 0} />
        <Metric label="Latence API" value={`${result?.latency_ms ?? 0} ms`} />
        <Metric label="Lignes analysées" value={rows.length} />
      </div>
      <div className="grid two">
        <section className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Analyse opérationnelle</h3>
            <Activity size={18} />
          </div>
          <div className="panel-body" style={{ height: 360 }}>
            {chartRows.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#dbe2dc" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="value" fill="#20705f" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty">Lancez PostgreSQL pour activer les métriques live.</div>
            )}
          </div>
        </section>
        <section className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Résultats</h3>
            <Database size={18} />
          </div>
          <div className="panel-body table-wrap">
            <DataTable rows={rows} />
          </div>
        </section>
      </div>
    </div>
  );
}

function ConversationsView() {
  const [conversations, setConversations] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    void apiGet<Record<string, unknown>[]>("/api/v1/conversations").then(setConversations);
  }, []);

  return (
    <section className="panel">
      <div className="panel-header">
        <h3 className="panel-title">Conversations enregistrées</h3>
        <Bot size={18} />
      </div>
      <div className="panel-body table-wrap">
        <DataTable rows={conversations} />
      </div>
    </section>
  );
}

function StatusView({
  health,
  metrics,
  onRefresh,
}: {
  health: Health | null;
  metrics: Metrics | null;
  onRefresh: () => Promise<void>;
}) {
  const routes = Object.entries(metrics?.agent_routes ?? {}).map(([agent, count]) => ({
    agent,
    count,
  }));

  return (
    <div className="grid two">
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Santé système</h3>
          <button className="secondary-button" onClick={onRefresh} type="button">
            Rafraîchir
          </button>
        </div>
        <div className="panel-body">
          <DataTable rows={[health ?? { status: "checking", database: "checking" }]} />
        </div>
      </section>
      <section className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Routage agentique</h3>
          <Activity size={18} />
        </div>
        <div className="panel-body">
          <div className="grid three">
            <Metric label="Requests" value={metrics?.requests ?? 0} />
            <Metric label="Errors" value={metrics?.errors ?? 0} />
            <Metric label="Routes" value={routes.length} />
          </div>
          <div className="table-wrap" style={{ marginTop: 16 }}>
            <DataTable rows={routes} />
          </div>
        </div>
      </section>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="panel metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function DataTable({ rows }: { rows: Record<string, unknown>[] }) {
  if (!rows.length) return <div className="empty">Aucune donnée disponible.</div>;
  const columns = Object.keys(rows[0]);
  return (
    <table>
      <thead>
        <tr>
          {columns.map((column) => (
            <th key={column}>{column}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, rowIndex) => (
          <tr key={rowIndex}>
            {columns.map((column) => (
              <td key={column}>{formatCell(row[column])}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function formatCell(value: unknown): string {
  if (value === null || value === undefined) return "-";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
