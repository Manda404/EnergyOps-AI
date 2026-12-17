"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { AGENT_ORDER, NODES, nodeLabel } from "@/lib/config";
import { type NodeStatus, useRunStore } from "@/lib/store";
import { cn } from "@/lib/utils";

const CHIP: Record<NodeStatus, { text: string; variant: "idle" | "run" | "done" | "error" | "skipped" }> = {
  idle: { text: "prêt", variant: "idle" },
  running: { text: "actif", variant: "run" },
  done: { text: "terminé", variant: "done" },
  error: { text: "erreur", variant: "error" },
  skipped: { text: "ignoré", variant: "skipped" },
};

export function AgentsPanel() {
  const nodeStats = useRunStore((s) => s.nodeStats);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Agents ({AGENT_ORDER.length})</CardTitle>
      </CardHeader>
      <CardContent className="px-2 py-1.5">
        <ul>
          {AGENT_ORDER.map((agent) => {
            const stat = nodeStats[agent];
            const status = stat?.status ?? "idle";
            return (
              <li key={agent} className={cn("grid grid-cols-[10px_76px_1fr_auto] items-center gap-2 rounded px-1 py-1.5", status === "skipped" && "opacity-60")}>
                <span
                  aria-hidden
                  className={cn(
                    "size-2 rounded-full",
                    status === "running" && "animate-blink-slow bg-run",
                    status === "done" && "bg-primary",
                    status === "error" && "bg-ko",
                    (status === "idle" || status === "skipped") && "bg-line",
                  )}
                />
                <span className="font-mono text-xs font-semibold">{nodeLabel(agent)}</span>
                <span className="truncate text-xs text-muted" title={stat?.summary ?? NODES[agent].note}>
                  {(status === "done" || status === "error") && stat?.summary ? stat.summary : NODES[agent].note}
                </span>
                <Badge variant={CHIP[status].variant}>{CHIP[status].text}</Badge>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
