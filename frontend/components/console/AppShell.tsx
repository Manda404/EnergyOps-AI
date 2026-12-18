"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TooltipProvider } from "@/components/ui/tooltip";
import { OPERATOR_NAME } from "@/lib/config";
import { cn } from "@/lib/utils";

import { ConsoleHeader } from "./ConsoleHeader";
import { Drawer } from "./Drawer";
import { NAV_ITEMS } from "./nav";
import { SessionStats } from "./SessionStats";
import { StatusPanel } from "./StatusPanel";
import { useDrawers } from "./ui-store";

function SessionCard() {
  const rows = [
    ["opérateur", OPERATOR_NAME],
    ["périmètre", "France"],
    ["opérations", "active"],
    ["module", "multi-agent"],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Session</CardTitle>
        <span aria-hidden className="size-2 animate-pulse-ok rounded-full bg-ok" />
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[13px]">
          {rows.map(([label, value]) => (
            <div key={label} className="contents">
              <dt className="text-muted">{label}</dt>
              <dd className="text-right font-mono">{value}</dd>
            </div>
          ))}
        </dl>
      </CardContent>
    </Card>
  );
}

function Controls() {
  const pathname = usePathname() ?? "";
  const close = useDrawers((s) => s.close);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Controls</CardTitle>
      </CardHeader>
      <nav aria-label="Navigation principale" className="p-1.5">
        <ul className="space-y-0.5">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname.startsWith(href);
            return (
              <li key={href}>
                <Link
                  href={href}
                  onClick={close}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "flex min-h-9 items-center gap-2.5 rounded-md px-2.5 text-sm",
                    active ? "bg-primary-tint font-semibold text-primary-dark" : "text-text hover:bg-primary-tint/60",
                  )}
                >
                  <Icon size={16} aria-hidden />
                  {label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </Card>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <TooltipProvider delayDuration={300}>
      <div className="grid h-dvh lg:grid-cols-[16rem_minmax(0,1fr)]">
        <Drawer side="left" label="Session, statut et navigation" className="lg:border-r lg:border-line">
          <SessionCard />
          <StatusPanel />
          <Controls />
          <SessionStats />
        </Drawer>
        <div className="flex min-h-0 min-w-0 flex-col">
          <ConsoleHeader />
          <div className="min-h-0 flex-1">{children}</div>
        </div>
      </div>
    </TooltipProvider>
  );
}
