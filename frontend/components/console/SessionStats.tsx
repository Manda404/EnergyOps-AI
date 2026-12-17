"use client";

import NumberFlow from "@number-flow/react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ROUTE_AGENTS } from "@/lib/config";
import { useRunStore } from "@/lib/store";

export function SessionStats() {
  const session = useRunStore((s) => s.session);
  const average = session.questions ? session.totalMs / session.questions / 1000 : 0;
  const max = Math.max(1, ...ROUTE_AGENTS.map((agent) => session.routes[agent]));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cette session</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <dl className="grid grid-cols-3 gap-2 text-center">
          <div>
            <dt className="text-[11px] text-muted">questions</dt>
            <dd className="font-mono text-lg font-semibold">
              <NumberFlow value={session.questions} locales="fr-FR" />
            </dd>
          </div>
          <div>
            <dt className="text-[11px] text-muted">moyenne</dt>
            <dd className="font-mono text-lg font-semibold">
              <NumberFlow value={average} locales="fr-FR" format={{ maximumFractionDigits: 1, minimumFractionDigits: 1 }} suffix=" s" />
            </dd>
          </div>
          <div>
            <dt className="text-[11px] text-muted">tokens</dt>
            <dd className="font-mono text-lg font-semibold">
              {session.tokens == null ? <span title="Le backend ne remonte pas encore les tokens">n/d</span> : <NumberFlow value={session.tokens} locales="fr-FR" />}
            </dd>
          </div>
        </dl>
        <ul className="space-y-1.5" aria-label="Routes choisies par le routeur">
          {ROUTE_AGENTS.map((agent) => (
            <li key={agent} className="grid grid-cols-[40px_1fr_24px] items-center gap-2 font-mono text-xs">
              <span>{agent.toUpperCase()}</span>
              <span className="h-2 overflow-hidden rounded-full bg-primary-tint">
                <span className="block h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${(session.routes[agent] / max) * 100}%` }} />
              </span>
              <span className="text-right tabular-nums">{session.routes[agent]}</span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
