"use client";

import { useCallback } from "react";

import { useRunStore } from "@/lib/store";
import { runChat } from "@/lib/stream";

/** Send one question through the stream and feed every event into the run store. */
export function useAsk() {
  return useCallback(async (question: string) => {
    const text = question.trim();
    const store = useRunStore.getState();
    if (!text || store.status === "running") return;
    store.startRun(text);
    try {
      await runChat(text, store.conversationId, (event) => useRunStore.getState().apply(event));
    } catch (error) {
      useRunStore.getState().apply({ type: "error", ts: Date.now(), message: error instanceof Error ? error.message : "Erreur inconnue" });
    }
  }, []);
}
