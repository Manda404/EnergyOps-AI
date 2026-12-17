import { cva, type VariantProps } from "class-variance-authority";
import type * as React from "react";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] font-medium whitespace-nowrap",
  {
    variants: {
      variant: {
        idle: "border-line bg-panel text-muted",
        run: "border-run bg-run-bg text-run-text",
        done: "border-primary-border bg-primary-light text-primary-dark",
        error: "border-ko bg-ko-bg text-ko-text",
        skipped: "border-line bg-surface text-muted",
        ok: "border-ok/40 bg-surface text-ok-text",
      },
    },
    defaultVariants: { variant: "idle" },
  },
);

function Badge({ className, variant, ...props }: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return <span data-slot="badge" className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
