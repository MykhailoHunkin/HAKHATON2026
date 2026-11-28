"use client";

import { useEffect, useRef, useState } from "react";

interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((e: { resultIndex: number; results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
}

type Ctor = new () => Recognition;

export default function VoiceButton({ onText, onUsed }: { onText: (t: string) => void; onUsed?: () => void }) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const rec = useRef<Recognition | null>(null);

  useEffect(() => {
    const w = window as unknown as { SpeechRecognition?: Ctor; webkitSpeechRecognition?: Ctor };
    setSupported(Boolean(w.SpeechRecognition || w.webkitSpeechRecognition));
  }, []);

  const toggle = () => {
    if (listening) {
      rec.current?.stop();
      return;
    }
    const w = window as unknown as { SpeechRecognition?: Ctor; webkitSpeechRecognition?: Ctor };
    const C = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!C) return;
    const r = new C();
    r.lang = "en-US";
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (e) => {
      let text = "";
      for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) text += e.results[i][0].transcript;
      if (text.trim()) {
        onText(text.trim());
        onUsed?.();
      }
    };
    r.onerror = (e) => setError(e.error === "not-allowed" ? "Microphone access was blocked." : "Couldn't hear you, try again.");
    r.onend = () => setListening(false);
    rec.current = r;
    setError(null);
    setListening(true);
    r.start();
  };

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={toggle}
        disabled={!supported}
        title={supported ? "Answer by voice" : "Voice input works in Chrome and Edge"}
        className={`btn ${listening ? "btn-primary" : "btn-ghost"}`}
      >
        {listening ? (
          <>
            <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-bad" /> Listening… tap to stop
          </>
        ) : (
          <>🎤 Say it out loud</>
        )}
      </button>
      {error && <span className="text-xs text-bad">{error}</span>}
      {!supported && <span className="text-xs text-muted">Voice works in Chrome / Edge</span>}
    </div>
  );
}
