"use client";

import { X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

import { useDrawers } from "./ui-store";

/** A side column: inline from 1024 px, an off-canvas drawer below. */
// Literal class lists so Tailwind can see them. The right column needs 1280 px: at 1024 the
// centre would be 444 px and the workflow graph unreadably small.
const BREAKPOINT = {
  lg: {
    backdrop: "lg:hidden",
    close: "lg:hidden",
    panel: "max-lg:fixed max-lg:inset-y-0 max-lg:z-40 max-lg:w-[min(21rem,88vw)] max-lg:shadow-xl max-lg:transition-transform max-lg:duration-200",
    left: "max-lg:left-0",
    right: "max-lg:right-0",
    hiddenLeft: "max-lg:-translate-x-full max-lg:invisible",
    hiddenRight: "max-lg:translate-x-full max-lg:invisible",
  },
  xl: {
    backdrop: "xl:hidden",
    close: "xl:hidden",
    panel: "max-xl:fixed max-xl:inset-y-0 max-xl:z-40 max-xl:w-[min(21rem,88vw)] max-xl:shadow-xl max-xl:transition-transform max-xl:duration-200",
    left: "max-xl:left-0",
    right: "max-xl:right-0",
    hiddenLeft: "max-xl:-translate-x-full max-xl:invisible",
    hiddenRight: "max-xl:translate-x-full max-xl:invisible",
  },
};

export function Drawer({
  side,
  label,
  className,
  children,
  inlineFrom = "lg",
}: {
  side: "left" | "right";
  label: string;
  className?: string;
  children: ReactNode;
  inlineFrom?: "lg" | "xl";
}) {
  const bp = BREAKPOINT[inlineFrom];
  const open = useDrawers((s) => s.open === side);
  const close = useDrawers((s) => s.close);
  const panel = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && close();
    window.addEventListener("keydown", onKey);
    panel.current?.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [open, close]);

  return (
    <>
      {open && <div aria-hidden className={cn("fixed inset-0 z-30 bg-text/30", bp.backdrop)} onClick={close} />}
      <aside
        ref={panel}
        tabIndex={-1}
        aria-label={label}
        className={cn(
          "flex flex-col gap-3 overflow-y-auto bg-bg p-3 outline-none",
          bp.panel,
          side === "left" ? bp.left : bp.right,
          !open && (side === "left" ? bp.hiddenLeft : bp.hiddenRight),
          className,
        )}
      >
        <Button variant="ghost" size="icon" className={cn("self-end", bp.close)} onClick={close} aria-label="Fermer le panneau">
          <X size={18} />
        </Button>
        {children}
      </aside>
    </>
  );
}
