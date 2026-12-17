import { apiPost } from "./api";
import { API_BASE, STREAM_SOURCE } from "./config";
import type { AgentNodeId, ChatResponse, NodeId, RunEvent } from "./types";

type Emit = (event: RunEvent) => void;

class StreamUnavailable extends Error {}

/** Run one question and emit normalized events. Falls back to POST /api/v1/chat when the
 * backend has no streaming endpoint, so the console still works against an older API. */
export async function runChat(question: string, conversationId: string | null, emit: Emit, signal?: AbortSignal) {
  const body = { message: question, conversation_id: conversationId };
  if (STREAM_SOURCE === "mock") {
    await readSse(await post("/api/mock-stream", body, signal), emit);
    return;
  }
  try {
    await readSse(await post(`${API_BASE}/api/v1/chat/stream`, body, signal), emit);
  } catch (error) {
    if (!(error instanceof StreamUnavailable)) throw error;
    emitFromResponse(await apiPost<ChatResponse>("/api/v1/chat", body, signal), emit);
  }
}

async function post(url: string, body: unknown, signal?: AbortSignal) {
  let response: Response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new StreamUnavailable(String(error));
  }
  if (response.status === 404 || response.status === 405) throw new StreamUnavailable(`HTTP ${response.status}`);
  if (!response.ok || !response.body) throw new Error(`Flux indisponible (HTTP ${response.status})`);
  return response;
}

async function readSse(response: Response, emit: Emit) {
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let finished = false;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    let boundary: number;
    while ((boundary = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      const data = block
        .split("\n")
        .filter((l) => l.startsWith("data:"))
        .map((l) => l.slice(5).trimStart())
        .join("\n");
      if (!data) continue;
      const event = JSON.parse(data) as RunEvent;
      if (event.type === "done" || event.type === "error") finished = true;
      emit(event);
    }
  }
  if (!finished) emit({ type: "error", ts: Date.now(), message: "Flux interrompu avant la fin du run." });
}

const GRAPH_ORDER: AgentNodeId[] = ["rag", "sql", "analysis", "web"];

// Fallback only: the non-streaming endpoint gives no per-node timing, so durations stay unknown.
function emitFromResponse(result: ChatResponse, emit: Emit) {
  const now = Date.now();
  const agents = GRAPH_ORDER.filter((agent) => result.selected_agents.includes(agent));
  const pass = (node: NodeId, summary?: string) => {
    emit({ type: "node_start", node, ts: now });
    emit({ type: "node_end", node, ts: now, duration_ms: null, summary });
  };
  emit({ type: "run_start", ts: now, conversation_id: result.conversation_id, question: "" });
  pass("__start__");
  pass("supervisor", `intent = ${result.intent}`);
  emit({ type: "route", ts: now, intent: result.intent, agents });
  for (const agent of agents) pass(agent);
  pass("synthesis");
  emit({ type: "token", text: result.answer });
  if (result.sql_query) emit({ type: "artifact", kind: "sql", data: { query: result.sql_query, rows: result.sql_results.slice(0, 50), row_count: result.sql_results.length } });
  if (result.analysis_results?.rows?.length) emit({ type: "artifact", kind: "chart", data: result.analysis_results });
  if (result.citations.length)
    emit({ type: "artifact", kind: "sources", data: { origin: "rag", items: result.citations.map((c) => ({ title: c.document, page: c.page, excerpt: c.excerpt })) } });
  if (result.web_results?.results?.length)
    emit({ type: "artifact", kind: "sources", data: { origin: "web", items: result.web_results.results.map((r) => ({ title: r.title ?? r.url ?? "Source web", url: r.url, score: r.score })) } });
  for (const error of result.errors) emit({ type: "warn", ts: now, message: error });
  pass("__end__");
  emit({ type: "done", ts: now, total_ms: result.latency_ms, conversation_id: result.conversation_id });
}
