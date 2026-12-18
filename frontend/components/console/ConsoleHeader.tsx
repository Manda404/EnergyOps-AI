"use client";

import { Menu, PanelRight, ShieldCheck, SquarePen } from "lucide-react";
import { usePathname } from "next/navigation";

import { Button } from "@/components/ui/button";
import { useRunStore } from "@/lib/store";
import { cn } from "@/lib/utils";

import { NAV_ITEMS } from "./nav";
import { useBlockedReason } from "./useAsk";
import { useDrawers } from "./ui-store";

export function ConsoleHeader() {
  const pathname = usePathname() ?? "";
  const running = useRunStore((s) => s.status === "running");
  const toggle = useDrawers((s) => s.toggle);
  const blocked = useBlockedReason();
  const hasMessages = useRunStore((s) => s.messages.length > 0);
  const openConversation = useRunStore((s) => s.openConversation);
  const section = pathname === "/chat" ? "WORKFLOW" : (NAV_ITEMS.find((item) => pathname.startsWith(item.href))?.label ?? "").toUpperCase();

  return (
    <header className="grid h-[84px] shrink-0 grid-cols-[1fr_auto_1fr] items-center gap-3 border-b border-line bg-panel px-4">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => toggle("left")} aria-label="Ouvrir la navigation">
          <Menu size={18} />
        </Button>
        <span className="font-mono text-xs font-semibold tracking-wider text-primary">{section}</span>
      </div>
      <div className="flex items-center gap-3 text-center">
        <ShieldCheck aria-hidden className="size-8 text-primary max-sm:hidden" />
        <div>
          <h1 className="text-[26px] leading-tight font-bold text-text">EnergyOps-AI</h1>
          <p className="text-[13px] text-muted max-md:hidden">Workflow multi-agent : RAG, SQL, analyse et recherche web</p>
        </div>
      </div>
      <div className="flex items-center justify-end gap-2">
        <span
          className={cn(
            "inline-flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-xs",
            running ? "border-run bg-run-bg text-run-text" : blocked ? "border-ko bg-ko-bg text-ko-text" : "border-line bg-surface text-ok-text",
          )}
        >
          <span aria-hidden className={cn("size-2 rounded-full", running ? "animate-blink-slow bg-run" : blocked ? "bg-ko" : "bg-ok")} />
          {running ? "run en cours" : blocked ? "bloqué" : "prêt"}
        </span>
        {pathname === "/chat" && (
          <Button variant="outline" size="sm" disabled={running || !hasMessages} onClick={() => openConversation(null, [])}>
            <SquarePen size={14} aria-hidden />
            <span className="max-sm:sr-only">Nouvelle conversation</span>
          </Button>
        )}
        {pathname === "/chat" && (
          <Button variant="ghost" size="icon" className="xl:hidden" onClick={() => toggle("right")} aria-label="Ouvrir l'activité et les agents">
            <PanelRight size={18} />
          </Button>
        )}
      </div>
    </header>
  );
}
