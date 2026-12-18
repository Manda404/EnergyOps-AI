"use client";

import { useCallback } from "react";

import { STREAM_SOURCE } from "@/lib/config";
import { blockedReason, useRunStore } from "@/lib/store";
import { runChat } from "@/lib/stream";

// The mock stream needs no backend, so only real runs wait for every service to be ok.
const reasonNow = (health: Parameters<typeof blockedReason>[0]) => (STREAM_SOURCE === "mock" ? null : blockedReason(health));

/** Why sending is refused right now (services not all ok), or null. */
export function useBlockedReason() {
  return useRunStore((s) => reasonNow(s.health));
}

/** Send one question through the stream and feed every event into the run store. */
export function useAsk() {
  return useCallback(async (question: string) => {
    const text = question.trim();
    const store = useRunStore.getState();
    if (!text || store.status === "running") return;
    const blocked = reasonNow(store.health);
    if (blocked) {
      store.apply({ type: "warn", ts: Date.now(), message: blocked });
      return;
    }
    store.startRun(text);
    try {
      await runChat(text, store.conversationId, (event) => useRunStore.getState().apply(event));
    } catch (error) {
      useRunStore.getState().apply({ type: "error", ts: Date.now(), message: error instanceof Error ? error.message : "Erreur inconnue" });
    }
  }, []);
}
