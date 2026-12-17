"use client";

import { useEffect } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { HEALTH_POLL_MS } from "@/lib/config";
import { SERVICES, isDegraded, useRunStore } from "@/lib/store";
import type { Health } from "@/lib/types";
import { cn } from "@/lib/utils";

export function StatusPanel() {
  const health = useRunStore((s) => s.health);
  const setHealth = useRunStore((s) => s.setHealth);

  useEffect(() => {
    let alive = true;
    const poll = async () => {
      try {
        const result = await apiGet<Health>("/health", AbortSignal.timeout(6000));
        if (alive) setHealth(result);
      } catch {
        if (alive) setHealth(null);
      }
    };
    void poll();
    const id = window.setInterval(poll, HEALTH_POLL_MS);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [setHealth]);

  const degraded = isDegraded(health);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Status</CardTitle>
        <span className={cn("font-mono text-[11px] font-semibold", !health ? "text-muted" : degraded ? "text-ko-text" : "text-ok-text")}>
          {!health ? "VÉRIFICATION…" : degraded ? "DÉGRADÉ" : "ONLINE"}
        </span>
      </CardHeader>
      <CardContent className="px-1.5 py-1.5">
        <ul className="font-mono text-[13px]">
          {SERVICES.map((service) => {
            const state = health?.[service] ?? "unknown";
            return (
              <li key={service} className={cn("flex items-center gap-2 rounded px-1.5 py-1", state === "down" && "bg-ko-bg text-ko-text")}>
                <span
                  aria-hidden
                  className={cn(
                    "size-2 rounded-full",
                    state === "ok" && "animate-pulse-ok bg-ok",
                    state === "down" && "animate-blink-ko bg-ko",
                    state === "unknown" && "bg-line",
                  )}
                />
                <span>{service}</span>
                <span className={cn("ml-auto", state === "ok" && "text-ok-text", state === "unknown" && "text-muted")}>
                  {state === "unknown" ? (health ? "n/d" : "…") : state}
                </span>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
