"use client";

import { create } from "zustand";

// Drawer state for the side columns below 1024 px.
export const useDrawers = create<{ open: "left" | "right" | null; toggle: (side: "left" | "right") => void; close: () => void }>()(
  (set) => ({
    open: null,
    toggle: (side) => set((s) => ({ open: s.open === side ? null : side })),
    close: () => set({ open: null }),
  }),
);
