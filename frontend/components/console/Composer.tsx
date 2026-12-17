"use client";

import { Send } from "lucide-react";
import { type FormEvent, useState } from "react";

import VoiceInput from "@/app/VoiceInput";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { API_BASE } from "@/lib/config";
import { useRunStore } from "@/lib/store";

import { useAsk } from "./useAsk";

export function Composer() {
  const [draft, setDraft] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const running = useRunStore((s) => s.status === "running");
  const ask = useAsk();

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.trim() || running) return;
    void ask(draft);
    setDraft("");
  }

  return (
    <form onSubmit={submit} className="shrink-0 rounded-lg border border-line bg-panel p-2">
      <div className="flex items-center gap-2">
        <label htmlFor="question" className="sr-only">
          Votre question
        </label>
        <Input
          id="question"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ex : Que signifie le code RC-51 ?"
          disabled={running}
          autoComplete="off"
          className="h-[52px]"
        />
        <VoiceInput
          apiBase={API_BASE}
          disabled={running}
          onError={setVoiceError}
          onText={(text) => setDraft((current) => [current, text].filter(Boolean).join(" "))}
        />
        <Button type="submit" size="icon-lg" disabled={running || !draft.trim()} aria-label="Envoyer la question">
          <Send size={18} aria-hidden />
        </Button>
      </div>
      {voiceError && (
        <p role="alert" className="mt-1.5 px-1 text-sm text-ko-text">
          {voiceError}
        </p>
      )}
    </form>
  );
}
