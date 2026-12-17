"use client";

import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  CheckCircle2,
  Clock,
  Database,
  FileText,
  Gauge,
  Network,
  RefreshCw,
  MessageSquareText,
  Send,
  ServerCog,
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

import VoiceInput from "./VoiceInput";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8002";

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
    chart?: {
      type?: string;
      x?: string;
      y?: string;
    } | null;
  } | null;
  web_results?: {
    provider?: string;
    query?: string;
    summary?: string;
    results?: {
      title?: string;
      url?: string;
      snippet?: string;
      score?: number | null;
    }[];
  } | null;
  errors: string[];
  latency_ms: number;
};

type Message = {
  role: Role;
  content: string;
  result?: ChatResponse;
};

type ServiceIssue = {
  title: string;
  summary: string;
  action: string;
  status: string;
  details: string[];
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
  avg_latency_ms?: number;
  recent_events?: Record<string, unknown>[];
};

const navItems = [
  { id: "chat" as const, label: "Assistant", icon: MessageSquareText },
  { id: "knowledge" as const, label: "Documents", icon: FileText },
  { id: "dashboard" as const, label: "Operations", icon: Gauge },
  { id: "conversations" as const, label: "Historique", icon: Bot },
  { id: "status" as const, label: "Systeme", icon: Activity },
];

const quickPrompts = [
  {
    agent: "rag",
    label: "RAG documentaire",
    prompt: "Que signifie le code RC-51 ?",
  },
  {
    agent: "sql + analysis",
    label: "SQL analytics",
    prompt: "Montre le nombre d'incidents par station en France.",
  },
  {
    agent: "web",
    label: "Recherche web",
    prompt: "Cherche sur internet les actualités récentes de TotalEnergies en France.",
  },
];

const agentCatalog = [
  {
    name: "Supervisor",
    detail: "comprend la requête et choisit les agents",
  },
  {
    name: "RAG",
    detail: "recherche hybride BM25 + vecteurs dans les documents",
  },
  {
    name: "SQL",
    detail: "génère et exécute des requêtes PostgreSQL contrôlées",
  },
  {
    name: "Analysis",
    detail: "analyse Pandas et prépare les visualisations",
  },
  {
    name: "Web",
    detail: "interroge Tavily ou You.com pour les infos externes",
  },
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
        <section className="console-card session-console">
          <div className="console-header">
            <span>
              <MessageSquareText size={14} />
              Session
            </span>
            <i />
          </div>
          <div className="brand">
            <div className="brand-mark">
              <ShieldCheck size={22} />
            </div>
            <div>
              <h1>EnergyOps-AI</h1>
              <p>par Rostand Surel</p>
            </div>
          </div>
          <div className="session-meta">
            <span>France operations</span>
            <strong>active</strong>
            <span>mode</span>
            <strong>multi-agent</strong>
          </div>
        </section>

        <section className="console-card">
          <div className="console-header">
            <span>
              <Gauge size={14} />
              Status
            </span>
            <strong>{health?.status === "ok" ? "online" : "check"}</strong>
          </div>
          <div className="status-lines">
            <span>
              <i className={health?.status === "ok" ? "dot online" : "dot warn"} />
              api
            </span>
            <strong>{health?.status ?? "checking"}</strong>
            <span>
              <i className={health?.database === "ok" ? "dot online" : "dot warn"} />
              postgres
            </span>
            <strong>{health?.database ?? "checking"}</strong>
            <span>
              <i className="dot online" />
              elasticsearch
            </span>
            <strong>hybrid</strong>
            <span>
              <i className="dot online" />
              langgraph
            </span>
            <strong>ready</strong>
          </div>
        </section>

        <section className="console-card">
          <div className="console-header">
            <span>
              <ServerCog size={14} />
              Controls
            </span>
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
                  <Icon size={17} />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </section>

        <section className="console-card sidebar-footer">
          <strong>Runtime stack</strong>
          <div className="runtime-list">
            <span>LangChain + LangGraph</span>
            <span>PostgreSQL analytics</span>
            <span>Elasticsearch hybrid RAG</span>
            <span>Tavily / You web agent</span>
          </div>
        </section>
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
  const [clock, setClock] = useState("");
  const copy = {
    chat: [
      "Chat",
      "EnergyOps-AI",
      "Assistant principal, RAG, SQL, analyse et recherche web.",
    ],
    knowledge: ["Knowledge base", "document index", "PDF, procédures, codes erreur et documents station."],
    dashboard: ["Operations", "station analytics", "KPI carburant, incidents, paiements et interventions."],
    conversations: ["Conversations", "session history", "Sessions, traces et feedbacks enregistrés."],
    status: ["System", "runtime observability", "Santé API, base relationnelle et routage agentique."],
  } satisfies Record<View, [string, string, string]>;

  useEffect(() => {
    const updateClock = () => {
      setClock(
        new Date().toLocaleTimeString("fr-FR", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        }),
      );
    };
    updateClock();
    const interval = window.setInterval(updateClock, 1000);
    return () => window.clearInterval(interval);
  }, []);

  return (
    <div className="topbar">
      <div className="topbar-copy">
        <p className="eyebrow">
          <MessageSquareText size={15} />
          {copy[view][0]}
          <span>huggingface</span>
        </p>
        <h2>{copy[view][1]}</h2>
        <p>{copy[view][2]}</p>
      </div>
      <div className="topbar-actions">
        <span className="clock-pill">
          <Clock size={14} />
          {clock}
        </span>
        <StatusPill label="API" value={health?.status ?? "checking"} />
        <StatusPill label="DB" value={health?.database ?? "checking"} />
      </div>
    </div>
  );
}

function StatusPill({ label, value }: { label: string; value: string }) {
  const healthy = value === "ok";
  return (
    <span className={healthy ? "status-pill ok" : "status-pill warning"}>
      {healthy ? <CheckCircle2 size={14} /> : <AlertTriangle size={14} />}
      {label} {value}
    </span>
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
    <div className="chat-layout">
      <section className="panel chat-window">
        <div className="chat-toolbar">
          <div>
            <span className="toolbar-kicker">Session</span>
            <strong>{conversationId ? conversationId.slice(0, 8) : "nouvelle"}</strong>
          </div>
          <div className="toolbar-status">
            <Network size={15} />
            Routage temps reel
          </div>
        </div>
        <div className="messages">
          {messages.length === 0 && (
            <div className="chat-empty-state">
              <div>
                <p className="empty-title">Pilotez vos opérations stations avec des agents IA.</p>
                <p className="empty-copy">
                  EnergyOps-AI transforme les questions métier en recherches documentaires,
                  requêtes SQL contrôlées, analyses visuelles et veille web exploitable.
                </p>
              </div>
              <div className="feature-grid">
                <div>
                  <strong>Documents</strong>
                  <span>Chatter avec vos PDF, procédures et codes erreur via RAG hybride.</span>
                </div>
                <div>
                  <strong>Données SQL</strong>
                  <span>Analyser stations, incidents, ventes, tickets SLA et interventions.</span>
                </div>
                <div>
                  <strong>Visualisation</strong>
                  <span>Transformer les résultats en graphiques et tableaux directement ici.</span>
                </div>
                <div>
                  <strong>Web</strong>
                  <span>Compléter les réponses avec Tavily ou You.com quand l’info est externe.</span>
                </div>
              </div>
              <div className="empty-prompts">
                <div>
                  <span className="toolbar-kicker">Prompts rapides</span>
                  <p>Choisissez un scénario pour tester un agent précis.</p>
                </div>
                <div className="quick-command-list inline-prompts">
                  {quickPrompts.map((item) => (
                    <button
                      className="quick-command"
                      disabled={loading}
                      key={item.agent}
                      onClick={() => sendMessage(item.prompt)}
                      type="button"
                    >
                      <span>{item.label}</span>
                      <strong>{item.prompt}</strong>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
          {messages.map((message, index) => (
            <ChatMessage message={message} key={`${message.role}-${index}`} />
          ))}
          {loading && (
            <div className="message assistant pending-message">
              <span className="pulse-dot" />
              Analyse multi-agent en cours...
            </div>
          )}
        </div>
        <form className="composer" onSubmit={submit}>
          <textarea
            aria-label="Message"
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ex: Que signifie le code RC-51 ?"
            value={input}
          />
          <VoiceInput
            apiBase={API_BASE}
            disabled={loading}
            onError={setError}
            onText={(text) => setInput((draft) => [draft, text].filter(Boolean).join(" "))}
          />
          <button className="icon-button" title="Envoyer" type="submit">
            <Send size={18} />
          </button>
        </form>
      </section>

      <aside className="context-rail">
        {error && <div className="error">{error}</div>}
        <section className="panel inspector-panel">
          <div className="panel-header compact">
            <h3 className="panel-title">
              <Activity size={15} />
              Activity
            </h3>
            <span className="rail-time">live</span>
          </div>
          <div className="panel-body event-stack">
            <EventRow level="INFO" message="Supervisor prêt pour router la requête." />
            <EventRow level="INFO" message="RAG hybride Elasticsearch disponible." />
            <EventRow level="INFO" message="SQL agent connecté à PostgreSQL." />
            {lastResult ? (
              <EventRow
                level={lastResult.errors.length ? "WARN" : "INFO"}
                message={`${lastResult.selected_agents.join(", ")} exécuté en ${
                  lastResult.latency_ms
                } ms.`}
              />
            ) : (
              <EventRow level="WARN" message="Aucune réponse utilisateur exécutée." />
            )}
          </div>
        </section>
        <section className="panel inspector-panel">
          <div className="panel-header compact">
            <h3 className="panel-title">
              <Network size={15} />
              Agents
            </h3>
            <span className="rail-time">{agentCatalog.length}</span>
          </div>
          <div className="panel-body agent-list">
            {agentCatalog.map((agent) => (
              <div className="agent-row" key={agent.name}>
                <strong>{agent.name}</strong>
                <span>{agent.detail}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel inspector-panel">
          <div className="panel-header compact">
            <h3 className="panel-title">
              <ServerCog size={15} />
              Trace agentique
            </h3>
            <span className={lastResult?.errors.length ? "rail-time warn" : "rail-time"}>
              {lastResult ? (lastResult.errors.length ? "partiel" : "ok") : "idle"}
            </span>
          </div>
          <div className="panel-body">
            {lastResult ? (
              <AgentTrace result={lastResult} />
            ) : (
              <p className="empty trace-empty">Envoyez une question pour voir le routage.</p>
            )}
          </div>
        </section>
      </aside>
    </div>
  );
}

function EventRow({ level, message }: { level: "INFO" | "WARN"; message: string }) {
  return (
    <div className="event-row">
      <span>{level}</span>
      <p>{message}</p>
    </div>
  );
}

function ChatMessage({ message }: { message: Message }) {
  if (message.role === "user") {
    return <div className="message user">{message.content}</div>;
  }

  const serviceIssue = message.result ? getServiceIssue(message.result) : null;
  const displayedContent = formatAssistantContent(message.content, serviceIssue);

  return (
    <div className="message assistant">
      <div className="message-label">EnergyOps-AI</div>
      <div className="assistant-answer">{displayedContent}</div>
      {serviceIssue && <ServiceIssueNotice issue={serviceIssue} />}
      {message.result && <InlineResultDetails result={message.result} />}
    </div>
  );
}

function ServiceIssueNotice({ issue }: { issue: ServiceIssue }) {
  return (
    <div className="service-notice" role="status">
      <div className="service-notice-icon">
        <AlertTriangle size={18} />
      </div>
      <div className="service-notice-content">
        <div className="service-notice-heading">
          <strong>{issue.title}</strong>
          <span>{issue.status}</span>
        </div>
        <p>{issue.summary}</p>
        <small>{issue.action}</small>
        <details className="technical-details">
          <summary>Détails techniques</summary>
          <ul>
            {issue.details.map((detail, index) => (
              <li key={`${detail}-${index}`}>{detail}</li>
            ))}
          </ul>
        </details>
      </div>
    </div>
  );
}

function InlineResultDetails({ result }: { result: ChatResponse }) {
  const rows = result.analysis_results?.rows?.length
    ? result.analysis_results.rows
    : result.sql_results;
  const chartRows = toChartRows(result);
  const cleanedErrors = result.errors.map(cleanTechnicalDetail);

  return (
    <div className="inline-result">
      <ResponseMeta result={result} />

      {result.errors.length > 0 && (
        <div className="inline-section diagnostics-section">
          <h4>
            <AlertTriangle size={14} />
            Diagnostics
          </h4>
          <ul className="diagnostic-list">
            {cleanedErrors.map((item, index) => (
              <li key={`${item}-${index}`}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {result.citations.length > 0 && (
        <div className="inline-section">
          <h4>Sources utilisées</h4>
          <ul className="inline-list">
            {result.citations.map((citation, index) => (
              <li key={`${citation.document}-${index}`}>
                <strong>{citation.document}</strong>
                <span>
                  Page {citation.page ?? "-"} · {citation.excerpt}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {result.sql_query && (
        <div className="inline-section">
          <h4>SQL exécuté</h4>
          <pre className="sql-block inline-sql">{result.sql_query}</pre>
        </div>
      )}

      {result.analysis_results?.summary && (
        <div className="inline-section">
          <h4>Résumé analyse</h4>
          <p>{result.analysis_results.summary}</p>
        </div>
      )}

      {result.web_results && (
        <div className="inline-section">
          <h4>Recherche web</h4>
          {result.web_results.summary && <p>{result.web_results.summary}</p>}
          {result.web_results.results?.length ? (
            <ul className="inline-list web-results">
              {result.web_results.results.slice(0, 4).map((item, index) => (
                <li key={`${item.url ?? item.title}-${index}`}>
                  {item.url ? (
                    <a href={item.url} target="_blank" rel="noreferrer">
                      {item.title || item.url}
                    </a>
                  ) : (
                    <strong>{item.title || "Source web"}</strong>
                  )}
                  {item.snippet && <span>{item.snippet}</span>}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      )}

      {chartRows.length > 0 && (
        <div className="inline-section">
          <h4>
            <BarChart3 size={14} />
            Visualisation
          </h4>
          <div className="mini-chart inline-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartRows}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(8, 126, 139, 0.16)" />
                <XAxis dataKey="name" tick={{ fill: "#5d6b7c", fontSize: 11 }} />
                <YAxis tick={{ fill: "#5d6b7c", fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#0ea5b7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {rows.length > 0 && (
        <div className="inline-section">
          <h4>Données retournées</h4>
          <div className="table-wrap compact-table">
            <DataTable rows={rows.slice(0, 8)} />
          </div>
        </div>
      )}
    </div>
  );
}

function ResponseMeta({ result }: { result: ChatResponse }) {
  return (
    <div className="response-meta">
      <div className="tag-row">
        <span className="tag intent-tag">{result.intent}</span>
        {result.selected_agents.map((agent) => (
          <span className="tag" key={agent}>
            {agent}
          </span>
        ))}
      </div>
      <span>{result.latency_ms} ms</span>
    </div>
  );
}

function AgentTrace({ result }: { result: ChatResponse }) {
  const traceRows = [
    ["Intent", result.intent],
    ["Agents", result.selected_agents.join(" -> ") || "-"],
    ["Latence", `${result.latency_ms} ms`],
    ["SQL", result.sql_query ? "requête exécutée" : "non utilisé"],
    ["Lignes", String(result.analysis_results?.rows?.length ?? result.sql_results.length)],
    ["Sources", String(result.citations.length)],
    ["Web", result.web_results?.provider ?? "non utilisé"],
  ];
  const status = result.errors.length ? "Exécution partielle" : "Exécution complète";

  return (
    <div className="agent-trace">
      <div className={result.errors.length ? "trace-status degraded" : "trace-status ok"}>
        <span>{status}</span>
        <strong>{result.selected_agents.length} agent(s)</strong>
      </div>
      <div className="trace-grid">
        {traceRows.map(([label, value]) => (
          <div className="trace-row" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      {result.errors.length > 0 && (
        <div className="trace-warning">
          <AlertTriangle size={14} />
          <span>{result.errors.length} diagnostic(s) à consulter dans le message.</span>
        </div>
      )}
    </div>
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
      <section className="panel data-panel">
        <div className="panel-header">
          <h3 className="panel-title">Documents indexés</h3>
          <FileText size={18} />
        </div>
        <div className="panel-body table-wrap">
          {error && <p className="error">{error}</p>}
          <DataTable rows={documents} />
        </div>
      </section>

      <section className="panel upload-panel">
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
  const chartRows = toChartRows(result ?? undefined);

  return (
    <div className="grid">
      <div className="grid three">
        <Metric label="Agents activés" value={result?.selected_agents.length ?? 0} />
        <Metric label="Latence API" value={`${result?.latency_ms ?? 0} ms`} />
        <Metric label="Lignes analysées" value={rows.length} />
      </div>
      <div className="grid two">
        <section className="panel chart-panel">
          <div className="panel-header">
            <h3 className="panel-title">Analyse opérationnelle</h3>
            <Activity size={18} />
          </div>
          <div className="panel-body chart-body">
            {chartRows.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(8, 126, 139, 0.16)" />
                  <XAxis dataKey="name" tick={{ fill: "#5d6b7c", fontSize: 11 }} />
                  <YAxis tick={{ fill: "#5d6b7c", fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#0ea5b7" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty">Lancez PostgreSQL pour activer les métriques live.</div>
            )}
          </div>
        </section>
        <section className="panel data-panel">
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

function toChartRows(result?: ChatResponse): { name: string; value: number }[] {
  const rows = result?.analysis_results?.rows ?? [];
  const chart = result?.analysis_results?.chart;
  if (!rows.length) return [];
  const xKey = chart?.x;
  const yKey = chart?.y;
  const grouped = new Map<string, number>();
  rows.forEach((row) => {
    const name = String(
      (xKey ? row[xKey] : undefined)
        ?? row.station_name
        ?? row.payment_scheme
        ?? row.response_code
        ?? row.category
        ?? row.region
        ?? row.queue
        ?? row.technician_team
        ?? row.station_id
        ?? "item",
    );
    const value = Number(
      (yKey ? row[yKey] : undefined)
        ?? row.incident_count
        ?? row.decline_rate_pct
        ?? row.occurrences
        ?? row.transactions
        ?? row.amount_at_risk
        ?? row.gross_sales
        ?? row.liters_sold
        ?? row.overdue_tickets
        ?? row.open_interventions
        ?? 0,
    );
    if (Number.isFinite(value)) {
      grouped.set(name, (grouped.get(name) ?? 0) + value);
    }
  });

  return Array.from(grouped, ([name, value]) => ({ name, value }))
    .sort((left, right) => right.value - left.value)
    .slice(0, 12);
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
            <RefreshCw size={15} />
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
          <ServerCog size={18} />
        </div>
        <div className="panel-body">
          <div className="grid three">
            <Metric label="Requests" value={metrics?.requests ?? 0} />
            <Metric label="Errors" value={metrics?.errors ?? 0} />
            <Metric label="Latence moy." value={`${metrics?.avg_latency_ms ?? 0} ms`} />
          </div>
          <div className="table-wrap" style={{ marginTop: 16 }}>
            <DataTable rows={routes} />
          </div>
          <div className="table-wrap" style={{ marginTop: 16 }}>
            <DataTable rows={metrics?.recent_events ?? []} />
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

function getServiceIssue(result: ChatResponse): ServiceIssue | null {
  if (!result.errors.length) return null;
  const combined = result.errors.join(" ").toLowerCase();
  const details = result.errors.map(cleanTechnicalDetail);

  if (
    combined.includes("hugging face") ||
    combined.includes("api-inference.huggingface.co") ||
    combined.includes("langchain chat model") ||
    combined.includes("llm") ||
    combined.includes("modèle") ||
    combined.includes("modele")
  ) {
    return {
      title: "Modèle LLM momentanément indisponible",
      status: "mode dégradé",
      summary:
        "EnergyOps-AI n'a pas pu contacter le modèle configuré pour une partie du raisonnement.",
      action:
        "Les agents locaux restent actifs; vérifiez la clé, le réseau ou basculez de provider si besoin.",
      details,
    };
  }

  if (
    combined.includes("you_api_key") ||
    combined.includes("tavily_api_key") ||
    combined.includes("recherche web") ||
    combined.includes("web")
  ) {
    return {
      title: "Recherche web indisponible",
      status: "agent web en attente",
      summary: "L'agent internet n'a pas pu récupérer de sources externes pour cette requête.",
      action: "La réponse peut continuer avec les données internes, SQL et documentaires.",
      details,
    };
  }

  return {
    title: "Réponse partielle",
    status: "à vérifier",
    summary: "Un agent a rencontré une limite pendant l'exécution de la requête.",
    action: "Les résultats disponibles sont affichés; les diagnostics précisent la partie concernée.",
    details,
  };
}

function formatAssistantContent(content: string, issue: ServiceIssue | null): string {
  if (!issue || !containsRawProviderError(content)) return content;
  return (
    "Je n'ai pas pu exécuter toute la chaîne multi-agent avec le modèle configuré. " +
    "Les résultats disponibles restent affichés ci-dessous avec les diagnostics."
  );
}

function containsRawProviderError(content: string): boolean {
  const lowered = content.toLowerCase();
  return (
    lowered.includes("httpsconnectionpool") ||
    lowered.includes("api-inference.huggingface.co") ||
    lowered.includes("max retries exceeded") ||
    lowered.includes("nameresolutionerror") ||
    lowered.includes("failed to resolve")
  );
}

function cleanTechnicalDetail(detail: string): string {
  const compact = detail.replace(/\s+/g, " ").trim();
  if (!compact) return "Erreur non renseignée.";
  if (compact.length <= 260) return compact;
  return `${compact.slice(0, 257).trim()}...`;
}
