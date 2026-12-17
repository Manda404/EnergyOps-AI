// Shapes shared by the SSE stream (backend /api/v1/chat/stream and the dev mock).

export type NodeId =
  | "__start__"
  | "supervisor"
  | "rag"
  | "sql"
  | "analysis"
  | "web"
  | "synthesis"
  | "__end__";

export type AgentNodeId = Exclude<NodeId, "__start__" | "__end__">;

export type Source = {
  title: string;
  page?: number | null;
  url?: string | null;
  score?: number | null;
  excerpt?: string | null;
};

export type SqlArtifact = {
  query: string;
  rows: Record<string, unknown>[];
  row_count: number;
};

export type ChartArtifact = {
  summary?: string | null;
  rows: Record<string, unknown>[];
  chart?: { type?: string; x?: string; y?: string } | null;
};

export type ArtifactEvent =
  | { type: "artifact"; kind: "sql"; data: SqlArtifact }
  | { type: "artifact"; kind: "chart"; data: ChartArtifact }
  | { type: "artifact"; kind: "sources"; data: { origin: "rag" | "web"; items: Source[] } };

export type RunEvent =
  | { type: "run_start"; ts: number; conversation_id?: string | null; question: string }
  | { type: "node_start"; node: NodeId; ts: number; input_preview?: string | null }
  | {
      type: "node_end";
      node: NodeId;
      ts: number;
      duration_ms: number | null;
      tokens?: number | null;
      status?: "ok" | "error";
      summary?: string | null;
      output_preview?: string | null;
    }
  | {
      type: "route";
      ts: number;
      intent: string;
      agents: AgentNodeId[];
      scores?: Partial<Record<"rag" | "sql" | "web", number>> | null;
    }
  | { type: "token"; text: string }
  | ArtifactEvent
  | { type: "warn"; ts: number; message: string }
  | { type: "done"; ts: number; total_ms: number; conversation_id?: string | null }
  | { type: "error"; ts: number; message: string };

export type ChatResponse = {
  conversation_id: string;
  intent: string;
  selected_agents: string[];
  answer: string;
  citations: { document: string; page?: number | null; excerpt: string; source?: string | null }[];
  retrieved_documents?: { filename: string; page?: number | null; score?: number | null }[];
  sql_query?: string | null;
  sql_results: Record<string, unknown>[];
  analysis_results?: ChartArtifact | null;
  web_results?: {
    summary?: string;
    results?: { title?: string; url?: string; snippet?: string; score?: number | null }[];
  } | null;
  errors: string[];
  latency_ms: number;
};

export type Health = {
  status: string;
  database: string;
  elasticsearch?: string;
  langgraph?: string;
};
