import { LoaderCircle, Mic, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

type Props = {
  apiBase: string;
  disabled: boolean;
  onText: (text: string) => void;
  onError: (message: string | null) => void;
};

export default function VoiceInput({ apiBase, disabled, onText, onError }: Props) {
  const [phase, setPhase] = useState<"idle" | "permission" | "record" | "upload">("idle");
  const recorder = useRef<MediaRecorder | null>(null);
  const session = useRef<AbortController | null>(null);

  useEffect(() => () => {
    session.current?.abort();
    recorder.current?.stream.getTracks().forEach(track => track.stop());
  }, []);

  async function toggle() {
    if (phase === "record") {
      recorder.current?.stop();
      return;
    }
    onError(null);
    const type = typeof MediaRecorder !== "undefined" &&
      ["audio/webm", "audio/mp4", "audio/ogg"].find(t => MediaRecorder.isTypeSupported(t));
    if (!type || !navigator.mediaDevices?.getUserMedia) {
      onError("Dictée indisponible. Utilisez un navigateur compatible sur HTTPS ou localhost.");
      return;
    }
    setPhase("permission");
    const controller = new AbortController();
    session.current = controller;
    const { signal } = controller;
    let stream: MediaStream | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (signal.aborted) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      const mic = new MediaRecorder(stream, { mimeType: type });
      recorder.current = mic;
      const parts: Blob[] = [];
      mic.ondataavailable = event => parts.push(event.data);
      mic.onerror = () => {
        controller.abort();
        mic.stream.getTracks().forEach(track => track.stop());
        setPhase("idle");
        onError("Enregistrement interrompu.");
      };
      mic.onstop = async () => {
        window.clearTimeout(timer);
        mic.stream.getTracks().forEach(track => track.stop());
        if (signal.aborted) return;
        setPhase("upload");
        const form = new FormData();
        form.append("file", new Blob(parts, { type }), "voice");
        try {
          const response = await fetch(apiBase + "/api/v1/audio/transcriptions", {
            method: "POST", body: form, signal,
          });
          const result = await response.json();
          if (signal.aborted) return;
          if (response.ok && result.text) onText(result.text);
          else onError(typeof result.detail === "string" ? result.detail : "Dictée impossible.");
        } catch {
          if (!signal.aborted) onError("Service de dictée inaccessible.");
        } finally {
          if (!signal.aborted) setPhase("idle");
        }
      };
      mic.start();
      const timer = window.setTimeout(() => {
        if (mic.state === "recording") mic.stop();
      }, 60000);
      setPhase("record");
    } catch {
      stream?.getTracks().forEach(track => track.stop());
      if (!signal.aborted) {
        onError("Micro inaccessible. Vérifiez les autorisations du navigateur.");
        setPhase("idle");
      }
    }
  }

  const label = {
    idle: "Dicter en français avec Groq (60 s maximum)",
    permission: "Autorisez le micro",
    record: "Arrêter et transcrire avec Groq",
    upload: "Transcription en cours",
  }[phase];
  return (
    <Button type="button" variant="outline" size="icon-lg" title={label} aria-label={label}
      aria-pressed={phase === "record"} onClick={toggle}
      disabled={phase === "permission" || phase === "upload" || (disabled && phase === "idle")}>
      {phase === "record" ? <Square size={18} fill="currentColor" /> :
        phase === "idle" ? <Mic size={18} /> : <LoaderCircle size={18} className="motion-safe:animate-spin" />}
    </Button>
  );
}
