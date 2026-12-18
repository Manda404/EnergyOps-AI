"use client";

import NumberFlow from "@number-flow/react";
import {
  Background,
  BackgroundVariant,
  type Edge,
  type EdgeProps,
  Handle,
  type Node,
  type NodeProps,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";
import { animate, useReducedMotion } from "motion/react";
import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { BASE_EDGES, NODES, nodeLabel } from "@/lib/config";
import { type NodeStat, type NodeStatus, useRunStore } from "@/lib/store";
import type { NodeId } from "@/lib/types";
import { cn, formatScore, formatSeconds } from "@/lib/utils";

type EdgeState = "idle" | "active" | "traversed" | "off";
type FlowNodeData = { node: NodeId; status: NodeStatus; stat?: NodeStat };
type FlowEdgeData = {
  state: EdgeState;
  dynamic: boolean;
  resting: boolean;
  onArrive?: () => void;
};
type FlowNode = Node<FlowNodeData, "step">;
type FlowEdge = Edge<FlowEdgeData, "step">;

const FLOW_MS = 900;

const STATUS_TEXT: Record<NodeStatus, string> = {
  idle: "en attente",
  running: "en cours",
  done: "terminé",
  error: "erreur",
  skipped: "ignoré",
};

/** Advance the token one recorded transition at a time; events arriving mid-animation queue up.
 * `arrived` counts finished glides for the current run; everything else is derived from it. */
function useTokenQueue(runId: number, visited: NodeId[], reduced: boolean) {
  const [progress, setProgress] = useState({ runId, arrived: 0 });
  const arrived = progress.runId === runId ? progress.arrived : 0;
  const target = visited.length;
  const shown =
    target === 0 ? 0 : reduced ? target : Math.min(1 + arrived, target); // the token starts on START
  const active =
    shown < target ? ([visited[shown - 1], visited[shown]] as const) : null;
  const arrive = useCallback(
    () =>
      setProgress((p) => ({
        runId,
        arrived: (p.runId === runId ? p.arrived : 0) + 1,
      })),
    [runId],
  );
  return { shown, active, arrive };
}

function LiveMs({ since }: { since: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 100);
    return () => window.clearInterval(id);
  }, []);
  return (
    <NumberFlow value={Math.max(0, now - since)} locales="fr-FR" suffix=" ms" />
  );
}

const StepNode = memo(function StepNode({ data }: NodeProps<FlowNode>) {
  const { node, status, stat } = data;
  const terminal = NODES[node].kind === "terminal";
  const label = nodeLabel(node);
  const duration =
    status === "running" && stat?.seenAt ? (
      <LiveMs since={stat.seenAt} />
    ) : stat?.durationMs != null && !terminal ? (
      <NumberFlow value={stat.durationMs} locales="fr-FR" suffix=" ms" />
    ) : null;

  return (
    <>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <Popover>
        <PopoverTrigger asChild>
          <button
            type="button"
            aria-label={`${label} : ${STATUS_TEXT[status]}. Détails du nœud`}
            className={cn(
              "nodrag flex h-11 flex-col justify-center border bg-surface px-2.5 font-mono text-xs text-text transition-[background-color,border-color,opacity] duration-300",
              // Duration sits under the label so nodes stay 112 px and the pipes between them stay long.
              terminal
                ? "w-[84px] items-center rounded-full"
                : "w-[112px] items-start rounded-md",
              status === "idle" && "border-line",
              status === "running" &&
                "animate-halo border-2 border-run bg-run-bg text-run-text",
              status === "done" &&
                "border-primary bg-primary-tint text-primary-dark",
              status === "error" && "border-2 border-ko bg-ko-bg text-ko-text",
              status === "skipped" && "border-line opacity-40",
            )}
          >
            <span className="flex items-center gap-1.5">
              <span
                aria-hidden
                className={cn(
                  "size-2 shrink-0 rounded-full",
                  status === "idle" && "bg-line",
                  status === "running" && "animate-blink-slow bg-run",
                  status === "done" && "bg-primary",
                  status === "error" && "bg-ko",
                  status === "skipped" && "bg-line",
                )}
              />
              <span className="font-semibold">{label}</span>
            </span>
            {!terminal && (
              <span className="h-3.5 pl-3.5 text-[11px] leading-none tabular-nums opacity-80">
                {duration}
              </span>
            )}
          </button>
        </PopoverTrigger>
        <PopoverContent side="bottom" className="font-mono text-xs">
          <p className="mb-2 flex items-center justify-between">
            <strong className="text-primary">{label}</strong>
            <span className="text-muted">{STATUS_TEXT[status]}</span>
          </p>
          <dl className="grid grid-cols-[88px_1fr] gap-x-2 gap-y-1.5">
            <dt className="text-muted">Entrée</dt>
            <dd className="break-words">{stat?.input || "—"}</dd>
            <dt className="text-muted">Sortie</dt>
            <dd className="break-words">
              {stat?.output || stat?.summary || "—"}
            </dd>
            <dt className="text-muted">Latence</dt>
            <dd>
              {stat?.durationMs != null
                ? `${stat.durationMs.toLocaleString("fr-FR")} ms`
                : "—"}
            </dd>
            <dt className="text-muted">Tokens</dt>
            <dd>
              {stat?.tokens != null
                ? stat.tokens.toLocaleString("fr-FR")
                : "n/d"}
            </dd>
          </dl>
        </PopoverContent>
      </Popover>
      <Handle type="source" position={Position.Right} isConnectable={false} />
    </>
  );
});

/** Pipe shape: run along the source lane, then bend in one smooth S just before the target, so
 * long edges (RAG → SYNTHÈSE) stay above the nodes they pass instead of cutting through them. */
function pipePath(sx: number, sy: number, tx: number, ty: number) {
  if (Math.abs(ty - sy) < 1) return `M ${sx} ${sy} L ${tx} ${ty}`;
  const k = 22;
  const bx = tx - 2 * k - 6;
  return `M ${sx} ${sy} L ${bx} ${sy} C ${bx + k} ${sy}, ${bx + k} ${ty}, ${bx + 2 * k} ${ty} L ${tx} ${ty}`;
}

const NODE_H = 44;
const nodeBox = (node: NodeId) => {
  const { x, y, kind } = NODES[node];
  return { x, y, w: kind === "terminal" ? 84 : 112 };
};

/** Path for a transition the base layout has no edge for. The graph runs agents one after the
 * other (RAG → SQL → ANALYSIS → WEB), but the layout stacks RAG/SQL/WEB in one column, so these
 * edges go down a column or back left: route them around the boxes instead of through them. */
function routedPath(source: NodeId, target: NodeId, sx: number, sy: number, tx: number, ty: number) {
  const a = nodeBox(source);
  const b = nodeBox(target);
  const r = 12;
  if (Math.abs(a.x - b.x) < 1) {
    const cx = a.x + a.w / 2;
    // Next box straight below: a short drop from bottom edge to top edge.
    if (b.y - (a.y + NODE_H) <= 30) return `M ${cx} ${a.y + NODE_H} L ${cx} ${b.y}`;
    // A box in between: bracket around the column's right side.
    const rx = a.x + a.w + 20;
    return `M ${sx} ${sy} L ${rx - r} ${sy} Q ${rx} ${sy} ${rx} ${sy + r} L ${rx} ${ty - r} Q ${rx} ${ty} ${rx - r} ${ty} L ${b.x + b.w} ${ty}`;
  }
  if (b.x < a.x) {
    // Backwards (ANALYSIS → WEB): drop from the bottom edge, then run left into the target's right side.
    const cx = a.x + a.w / 2;
    return `M ${cx} ${a.y + NODE_H} L ${cx} ${ty - r} Q ${cx} ${ty} ${cx - r} ${ty} L ${b.x + b.w} ${ty}`;
  }
  if (Math.abs(ty - sy) < 1) {
    // Same row with boxes in between (ROUTER → ANALYSIS): dip into the corridor under the row.
    const lane = sy + NODE_H / 2 + 11;
    return `M ${sx} ${sy} C ${sx + 22} ${sy}, ${sx + 22} ${lane}, ${sx + 44} ${lane} L ${tx - 44} ${lane} C ${tx - 22} ${lane}, ${tx - 22} ${ty}, ${tx} ${ty}`;
  }
  return pipePath(sx, sy, tx, ty);
}

function StepEdge({
  id,
  source,
  target,
  sourceX,
  sourceY,
  targetX,
  targetY,
  data,
}: EdgeProps<FlowEdge>) {
  const state = data?.state ?? "idle";
  const path = data?.dynamic
    ? routedPath(source as NodeId, target as NodeId, sourceX, sourceY, targetX, targetY)
    : pipePath(sourceX, sourceY, targetX, targetY);

  const fillRef = useRef<SVGPathElement>(null);
  const headRef = useRef<SVGGElement>(null);
  const arriveRef = useRef(data?.onArrive);
  useEffect(() => {
    arriveRef.current = data?.onArrive;
  });

  // Fill the pipe like a liquid: the stroke is revealed from source to target while a glowing
  // front rides its tip. Written straight to the DOM, so no re-render per frame.
  useEffect(() => {
    const fill = fillRef.current;
    const head = headRef.current;
    if (state !== "active" || !fill || !head) return;
    const length = fill.getTotalLength();
    fill.style.strokeDasharray = `${length}`;
    head.style.opacity = "1";
    const controls = animate(0, 1, {
      duration: FLOW_MS / 1000,
      ease: [0.45, 0, 0.25, 1],
      onUpdate: (p) => {
        fill.style.strokeDashoffset = `${length * (1 - p)}`;
        const point = fill.getPointAtLength(p * length);
        head.setAttribute("transform", `translate(${point.x} ${point.y})`);
      },
      onComplete: () => {
        head.style.opacity = "0";
        arriveRef.current?.();
      },
    });
    return () => controls.stop();
  }, [state, path]);

  const glow = `flow-glow-${id}`;
  return (
    <g className={cn(state === "off" && "opacity-40")}>
      {/* The pipe itself, always drawn. */}
      <path
        d={path}
        fill="none"
        strokeLinecap="round"
        strokeWidth={8}
        stroke={
          state === "off"
            ? "var(--color-edge-off)"
            : "var(--color-primary-tint)"
        }
      />
      {/* The fluid: animated in while active, full once traversed. */}
      {(state === "active" || state === "traversed") && (
        <path
          key={state}
          ref={fillRef}
          d={path}
          fill="none"
          strokeLinecap="round"
          strokeWidth={5}
          stroke="var(--color-primary)"
          style={
            state === "active"
              ? { strokeDasharray: 9999, strokeDashoffset: 9999 }
              : undefined
          }
        />
      )}
      {/* Slow current inside filled pipes, so the graph keeps feeding after the run. */}
      {state === "traversed" && (
        <path
          d={path}
          fill="none"
          strokeLinecap="round"
          strokeWidth={2}
          stroke="var(--color-primary-light)"
          strokeDasharray="2 22"
          className="animate-dash"
        />
      )}
      {state === "active" && (
        <g ref={headRef} style={{ opacity: 0 }}>
          <defs>
            <radialGradient id={glow}>
              <stop
                offset="0%"
                stopColor="var(--color-run)"
                stopOpacity={0.55}
              />
              <stop
                offset="100%"
                stopColor="var(--color-run)"
                stopOpacity={0}
              />
            </radialGradient>
          </defs>
          <circle r={13} fill={`url(#${glow})`} />
          <circle
            r={4.5}
            fill="var(--color-run)"
            stroke="white"
            strokeWidth={1.5}
          />
        </g>
      )}
      {data?.resting && (
        <circle
          cx={sourceX + 4}
          cy={sourceY}
          r={5}
          fill="var(--color-run)"
          stroke="white"
          strokeWidth={2}
          className="animate-blink-slow"
        />
      )}
    </g>
  );
}

const nodeTypes = { step: StepNode };
const edgeTypes = { step: StepEdge };

function displayStatus(
  node: NodeId,
  reached: boolean,
  stat?: NodeStat,
): NodeStatus {
  if (stat?.status === "skipped") return "skipped";
  if (!reached || !stat) return "idle";
  return stat.status;
}

function Flow() {
  const reduced = useReducedMotion() ?? false;
  const runId = useRunStore((s) => s.runId);
  const visited = useRunStore((s) => s.visited);
  const nodeStats = useRunStore((s) => s.nodeStats);
  const runStatus = useRunStore((s) => s.status);
  const { shown, active, arrive } = useTokenQueue(runId, visited, reduced);
  const { fitView } = useReactFlow();
  const wrapper = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = wrapper.current;
    if (!el) return;
    const observer = new ResizeObserver(() => void fitView({ padding: 0.06 }));
    observer.observe(el);
    return () => observer.disconnect();
  }, [fitView]);

  const reached = useMemo(
    () => new Set(visited.slice(0, shown)),
    [visited, shown],
  );

  const nodes: FlowNode[] = useMemo(
    () =>
      (Object.keys(NODES) as NodeId[]).map((id) => ({
        id,
        type: "step",
        position: { x: NODES[id].x, y: NODES[id].y },
        data: {
          node: id,
          status: displayStatus(id, reached.has(id), nodeStats[id]),
          stat: nodeStats[id],
        },
      })),
    [reached, nodeStats],
  );

  const edges: FlowEdge[] = useMemo(() => {
    const walked = visited
      .slice(0, shown)
      .slice(1)
      .map((node, i) => `${visited[i]}->${node}`);
    const activeId = active ? `${active[0]}->${active[1]}` : null;
    const pairs = new Map(
      BASE_EDGES.map(([s, t]) => [`${s}->${t}`, { s, t, dynamic: false }]),
    );
    for (let i = 1; i < visited.length; i += 1) {
      const id = `${visited[i - 1]}->${visited[i]}`;
      if (!pairs.has(id))
        pairs.set(id, { s: visited[i - 1], t: visited[i], dynamic: true });
    }
    return [...pairs].map(([id, { s, t, dynamic }]) => {
      const off =
        nodeStats[s]?.status === "skipped" ||
        nodeStats[t]?.status === "skipped";
      const state: EdgeState =
        id === activeId
          ? "active"
          : walked.includes(id)
            ? "traversed"
            : off
              ? "off"
              : "idle";
      return {
        id,
        source: s,
        target: t,
        type: "step",
        zIndex: state === "active" || state === "traversed" ? 1 : 0,
        data: {
          state,
          dynamic,
          resting:
            id === "__start__->supervisor" &&
            runStatus !== "running" &&
            visited.length === 0,
          onArrive: id === activeId ? arrive : undefined,
        },
      };
    });
  }, [visited, shown, active, nodeStats, runStatus, arrive]);

  return (
    <div ref={wrapper} className="h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        fitViewOptions={{ padding: 0.06 }}
        nodesDraggable={false}
        nodesConnectable={false}
        nodesFocusable={false}
        edgesFocusable={false}
        elementsSelectable={false}
        panOnDrag={false}
        zoomOnScroll={false}
        zoomOnPinch={false}
        zoomOnDoubleClick={false}
        preventScrolling={false}
        minZoom={0.4}
        aria-label="Graphe du workflow multi-agent"
      >
        <Background
          variant={BackgroundVariant.Dots}
          gap={16}
          size={1.6}
          color="var(--color-grid)"
        />
      </ReactFlow>
    </div>
  );
}

function StatusLine() {
  const status = useRunStore((s) => s.status);
  const visited = useRunStore((s) => s.visited);
  const nodeStats = useRunStore((s) => s.nodeStats);
  const route = useRunStore((s) => s.route);
  const totalMs = useRunStore((s) => s.totalMs);

  let text = "Prêt : posez une question pour lancer le routage.";
  if (status === "running") {
    const current = [...visited]
      .reverse()
      .find((n) => nodeStats[n]?.status === "running");
    const score = route?.scores?.[route.intent as "rag" | "sql" | "web"];
    text = [
      current ? `${nodeLabel(current)} en cours` : "démarrage",
      route
        ? `intent = ${route.intent}${score == null ? "" : ` (${formatScore(score)})`}`
        : null,
    ]
      .filter(Boolean)
      .join(" · ");
  } else if (visited.length) {
    text = `${visited.map(nodeLabel).join(" → ")}${totalMs != null ? ` · ${formatSeconds(totalMs)}` : ""}${status === "error" ? " · échec" : ""}`;
  }
  return (
    <p aria-live="polite" className="truncate font-mono text-xs text-muted">
      {text}
    </p>
  );
}

export function WorkflowBand() {
  return (
    <section
      aria-labelledby="routing-title"
      className="flex h-[232px] shrink-0 flex-col overflow-hidden rounded-lg border border-line bg-surface"
    >
      <div className="flex items-center gap-3 border-b border-line px-3 py-2">
        <h2
          id="routing-title"
          className="shrink-0 font-mono text-xs font-semibold tracking-wider text-primary"
        >
          ROUTAGE TEMPS RÉEL
        </h2>
        <div className="min-w-0 flex-1 text-right">
          <StatusLine />
        </div>
      </div>
      <div className="min-h-0 flex-1">
        <ReactFlowProvider>
          <Flow />
        </ReactFlowProvider>
      </div>
    </section>
  );
}
