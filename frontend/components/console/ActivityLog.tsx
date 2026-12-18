"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef } from "react";

import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { type LogLevel, useRunStore } from "@/lib/store";
import { cn, formatClock } from "@/lib/utils";

const LEVEL_CLASS: Record<LogLevel, string> = {
  INFO: "text-primary",
  ROUTE: "text-warn",
  OK: "text-ok-text",
  WARN: "text-ko-text",
};

export function ActivityLog() {
  const log = useRunStore((s) => s.log);
  const viewport = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = viewport.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [log.length]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          Activity <span className="text-muted">·</span>
          <span className="inline-flex items-center gap-1 text-ok-text">
            <span aria-hidden className="size-1.5 animate-pulse-ok rounded-full bg-ok" />
            LIVE
          </span>
        </CardTitle>
      </CardHeader>
      <ScrollArea className="h-[208px]" viewportRef={viewport}>
        {log.length === 0 ? (
          <p className="px-3 py-3 text-sm text-muted">Aucun événement pour l&apos;instant.</p>
        ) : (
          <ol className="px-3 py-2 font-mono text-[12px] leading-5" aria-label="Journal d'activité">
            <AnimatePresence initial={false}>
              {log.map((entry) => (
                <motion.li
                  key={entry.id}
                  initial={{ opacity: 0, y: 4 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.18 }}
                  className="grid grid-cols-[8ch_5ch_minmax(0,1fr)] gap-x-2"
                >
                  <time className="text-muted tabular-nums">{formatClock(entry.ts)}</time>
                  <span className={cn("font-semibold", LEVEL_CLASS[entry.level])}>{entry.level}</span>
                  <span className="break-words">{entry.message}</span>
                </motion.li>
              ))}
            </AnimatePresence>
          </ol>
        )}
      </ScrollArea>
    </Card>
  );
}
