// Dev-only SSE mock: replays scripted runs with the same event shapes as
// POST /api/v1/chat/stream, so the console can be built without the backend.
// Enable with NEXT_PUBLIC_STREAM_SOURCE=mock. Scenario: ?scenario=rag|sql|web, else keywords.

import type { RunEvent } from "@/lib/types";

// Distributive omit: keeps each event variant intact; the stream stamps ts when sending.
type WithoutTs<T> = T extends unknown ? Omit<T, "ts"> & { ts?: number } : never;
type Step = { wait: number; event: WithoutTs<RunEvent> };

const RAG_ANSWER = `**RC-51 = fonds insuffisants ou refus de l'émetteur.** Le refus vient de la banque du client, pas de la station.

À faire avec le gérant :
1. Proposer un autre moyen de paiement au client.
2. Vérifier si les refus RC-51 se concentrent sur **un seul terminal** ou **un seul réseau de carte** : dans ce cas, ce n'est plus un problème client mais un incident terminal.

*Source : Payment Gateway Error Codes, page 1.*`;

const SQL_ANSWER = `Sur les 30 derniers jours, **Paris Porte de Saint-Cloud** concentre le plus d'incidents (**14**), devant Lyon Part-Dieu (11) et Marseille Prado (9).

Les trois premières stations représentent **38 %** des incidents du réseau : une revue terrain ciblée sur ces sites aurait le plus d'effet.`;

const WEB_ANSWER = `Trois informations récentes ressortent sur les **bornes de recharge** :

- le déploiement de bornes haute puissance continue sur les grands axes ;
- la réglementation impose désormais le **paiement par carte bancaire sans abonnement** sur les nouvelles bornes publiques ;
- plusieurs opérateurs annoncent une hausse de l'utilisation sur les aires d'autoroute.

*À recouper : ce sont des sources web externes, pas des données EnergyOps.*`;

const incidents = [
  ["TotalEnergies Paris Porte de Saint-Cloud", 14],
  ["TotalEnergies Lyon Part-Dieu", 11],
  ["TotalEnergies Marseille Prado", 9],
  ["TotalEnergies Lille Grand Palais", 7],
  ["TotalEnergies Nantes Beaulieu", 6],
  ["TotalEnergies Bordeaux Lac", 5],
].map(([station_name, incident_count]) => ({ station_name, incident_count }));

function tokens(text: string, wait = 35): Step[] {
  return (text.match(/\S+\s*/g) ?? []).map((chunk) => ({ wait, event: { type: "token", text: chunk } }));
}

function node(name: string, ms: number, summary: string, extra: Record<string, unknown> = {}): Step[] {
  return [
    { wait: 0, event: { type: "node_start", node: name, input_preview: extra.input ?? null } as Step["event"] },
    {
      wait: ms,
      event: {
        type: "node_end",
        node: name,
        duration_ms: ms,
        tokens: extra.tokens ?? null,
        status: "ok",
        summary,
        output_preview: extra.output ?? summary,
      } as Step["event"],
    },
  ];
}

function scenario(kind: "rag" | "sql" | "web", question: string): Step[] {
  const start: Step[] = [
    { wait: 0, event: { type: "run_start", question, conversation_id: "mock-session" } },
    ...node("__start__", 40, "question reçue"),
  ];
  const end: Step[] = [...node("__end__", 30, "fin")];

  if (kind === "rag") {
    return [
      ...start,
      ...node("supervisor", 620, "intent = rag", { input: question, tokens: 210, output: '{"intent": "rag", "agents": ["rag"]}' }),
      { wait: 0, event: { type: "route", intent: "rag", agents: ["rag"], scores: { rag: 0.91, sql: 0.06, web: 0.03 } } },
      ...node("rag", 840, "4 passages, 2 documents", { input: question, output: "payment_gateway_error_codes.txt (0,93), card_decline_codes_extended.txt (0,71)" }),
      { wait: 0, event: { type: "artifact", kind: "sources", data: { origin: "rag", items: [
        { title: "Payment Gateway Error Codes", page: 1, score: 0.93, excerpt: "RC-51 means insufficient funds or issuer refusal." },
        { title: "Card Decline Response Codes - Extended", page: 1, score: 0.71, excerpt: "RC-05 Do not honor. Generic refusal from the issuer." },
      ] } } },
      { wait: 0, event: { type: "node_start", node: "synthesis", input_preview: "4 passages documentaires" } },
      ...tokens(RAG_ANSWER),
      { wait: 80, event: { type: "node_end", node: "synthesis", duration_ms: 2310, tokens: 486, status: "ok", summary: "réponse citée", output_preview: "réponse de 6 lignes, 1 source" } },
      ...end,
    ];
  }
  if (kind === "sql") {
    return [
      ...start,
      ...node("supervisor", 540, "intent = sql", { input: question, tokens: 198, output: '{"intent": "sql", "agents": ["sql", "analysis"]}' }),
      { wait: 0, event: { type: "route", intent: "sql", agents: ["sql", "analysis"], scores: { sql: 0.82, rag: 0.11, web: 0.07 } } },
      ...node("sql", 1120, "412 lignes", { input: question, tokens: 344, output: "412 lignes (stations × incidents)" }),
      { wait: 0, event: { type: "artifact", kind: "sql", data: {
        query: "SELECT s.station_name, COUNT(i.incident_id) AS incident_count\nFROM incidents i\nJOIN stations s ON s.station_id = i.station_id\nGROUP BY s.station_name\nORDER BY incident_count DESC\nLIMIT 100",
        rows: incidents, row_count: 412,
      } } },
      ...node("analysis", 380, "6 stations agrégées", { output: "graphique barres : station_name × incident_count" }),
      { wait: 0, event: { type: "artifact", kind: "chart", data: { summary: "Incidents par station", rows: incidents, chart: { type: "bar", x: "station_name", y: "incident_count" } } } },
      { wait: 0, event: { type: "node_start", node: "synthesis", input_preview: "412 lignes + analyse" } },
      ...tokens(SQL_ANSWER),
      { wait: 80, event: { type: "node_end", node: "synthesis", duration_ms: 1890, tokens: 402, status: "ok", summary: "réponse chiffrée", output_preview: "synthèse de 2 paragraphes" } },
      ...end,
    ];
  }
  return [
    ...start,
    ...node("supervisor", 580, "intent = web", { input: question, tokens: 205, output: '{"intent": "web", "agents": ["web"]}' }),
    { wait: 0, event: { type: "route", intent: "web", agents: ["web"], scores: { web: 0.88, rag: 0.08, sql: 0.04 } } },
    ...node("web", 1680, "5 résultats", { input: "actualités bornes de recharge", output: "5 résultats (You.com)" }),
    { wait: 0, event: { type: "artifact", kind: "sources", data: { origin: "web", items: [
      { title: "Bornes de recharge : le paiement par carte devient la norme", url: "https://example.com/actu/paiement-bornes", score: 0.84 },
      { title: "Recharge haute puissance : bilan du déploiement sur autoroute", url: "https://example.com/actu/hpc-autoroute", score: 0.79 },
      { title: "Usage des bornes publiques en hausse", url: "https://example.com/actu/usage-bornes", score: 0.66 },
    ] } } },
    { wait: 0, event: { type: "node_start", node: "synthesis", input_preview: "5 résultats web" } },
    ...tokens(WEB_ANSWER),
    { wait: 80, event: { type: "node_end", node: "synthesis", duration_ms: 2040, tokens: 451, status: "ok", summary: "synthèse web", output_preview: "3 points clés, 3 sources" } },
    ...end,
  ];
}

function pick(question: string, forced: string | null): "rag" | "sql" | "web" {
  if (forced === "rag" || forced === "sql" || forced === "web") return forced;
  const q = question.toLowerCase();
  if (/(internet|actualit|web|borne)/.test(q)) return "web";
  if (/(incident|station|combien|nombre|sql|heartbeat|site)/.test(q)) return "sql";
  return "rag";
}

export async function POST(request: Request) {
  const { message = "" } = (await request.json().catch(() => ({}))) as { message?: string };
  const steps = scenario(pick(message, new URL(request.url).searchParams.get("scenario")), message);
  const encoder = new TextEncoder();
  const started = Date.now();

  const stream = new ReadableStream({
    async start(controller) {
      for (const step of steps) {
        if (request.signal.aborted) break;
        if (step.wait) await new Promise((resolve) => setTimeout(resolve, step.wait));
        const event = step.event.type === "token" ? step.event : { ...step.event, ts: Date.now() };
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));
      }
      const done = { type: "done", ts: Date.now(), total_ms: Date.now() - started, conversation_id: "mock-session" };
      controller.enqueue(encoder.encode(`data: ${JSON.stringify(done)}\n\n`));
      controller.close();
    },
  });

  return new Response(stream, {
    headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-cache, no-transform", Connection: "keep-alive" },
  });
}
