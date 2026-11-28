"use client";

import { useRef, useState } from "react";
import { recordPhotoHelp } from "@/lib/progress";
import type { PhotoHelp } from "@/lib/types";

export default function PhotoPage() {
  const input = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [file, setFile] = useState<{ data: string; mediaType: string } | null>(null);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [help, setHelp] = useState<PhotoHelp | null>(null);
  const [mode, setMode] = useState<"live" | "demo" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [hints, setHints] = useState(0);
  const [showExample, setShowExample] = useState(false);

  const onFile = (f: File | undefined) => {
    if (!f) return;
    if (f.size > 5 * 1024 * 1024) return setError("Please use an image under 5 MB.");
    setError(null);
    const reader = new FileReader();
    reader.onload = () => {
      const url = String(reader.result);
      setPreview(url);
      setFile({ data: url.split(",")[1] ?? "", mediaType: f.type });
    };
    reader.readAsDataURL(f);
  };

  const send = async () => {
    setLoading(true);
    setError(null);
    setHelp(null);
    setHints(0);
    setShowExample(false);
    try {
      const res = await fetch("/api/photo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data: file?.data ?? "", mediaType: file?.mediaType ?? "", note }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || "Something went wrong");
      setHelp(d.help);
      setMode(d.mode);
      recordPhotoHelp();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-5xl font-extrabold">📷 Photo help</h1>
        <p className="mt-2 text-lg text-muted">Snap a textbook problem. You’ll get hints and a similar solved example — the thinking stays yours.</p>
      </header>

      <div className="grid grid-cols-[420px_1fr] gap-6">
        <div className="panel space-y-4 p-6">
          <button
            onClick={() => input.current?.click()}
            className="grid aspect-[4/3] w-full place-items-center overflow-hidden rounded-2xl border-2 border-dashed border-line bg-bg-2 transition hover:border-ember/60"
          >
            {preview ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={preview} alt="Your problem" className="h-full w-full object-contain" />
            ) : (
              <div className="text-center text-muted">
                <div className="text-5xl">🖼️</div>
                <div className="mt-2 font-semibold text-text">Click to upload a photo</div>
                <div className="text-sm">JPG, PNG or WebP · up to 5 MB</div>
              </div>
            )}
          </button>
          <input ref={input} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => onFile(e.target.files?.[0])} />
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            rows={2}
            placeholder="Anything to add? e.g. “I don't know where to start”"
            className="w-full rounded-xl border border-line bg-bg-2 p-3 focus:border-ember/70"
          />
          <button onClick={send} disabled={loading} className="btn btn-primary h-12 w-full text-base">
            {loading ? "Reading your problem…" : file ? "Get hints" : "Try with a demo problem"}
          </button>
          {error && <p className="text-sm text-bad">{error}</p>}
        </div>

        <div className="space-y-5">
          {!help && !loading && (
            <div className="panel grid h-full min-h-72 place-items-center p-10 text-center text-muted">
              <div>
                <div className="text-5xl">🧩</div>
                <p className="mt-3 text-lg">Your hints will appear here, one at a time.</p>
                <p className="text-sm">We never show the final answer to your homework.</p>
              </div>
            </div>
          )}
          {loading && <div className="skeleton h-72 w-full" />}
          {help && (
            <>
              {mode === "demo" && (
                <p className="rounded-xl bg-ember/10 p-3 text-sm ring-1 ring-ember/30">Demo mode: showing a prepared fractions example. Add an API key to read real photos.</p>
              )}
              <div className="panel rise p-6">
                <div className="eyebrow">Your problem</div>
                <p className="mt-1 text-lg">{help.problem}</p>
                <div className="mt-4 rounded-xl bg-info/10 p-4 ring-1 ring-info/30">
                  <span className="font-semibold text-info">Key idea:</span> {help.concept}
                </div>
              </div>
              <div className="panel rise p-6">
                <div className="font-display text-xl font-bold">💡 Hints</div>
                <div className="mt-4 space-y-3">
                  {help.hints.map((h, i) =>
                    i < hints ? (
                      <div key={i} className="rise rounded-xl border border-ember/30 bg-ember/10 p-4">
                        <div className="text-xs font-bold text-ember-2">{"💡".repeat(i + 1)} Hint {i + 1}</div>
                        <p className="mt-1 text-lg">{h}</p>
                      </div>
                    ) : null,
                  )}
                  {hints < help.hints.length ? (
                    <button onClick={() => setHints((n) => n + 1)} className="btn btn-ghost w-full border-dashed">
                      🔓 Open hint {hints + 1}
                    </button>
                  ) : !showExample ? (
                    <button onClick={() => setShowExample(true)} className="btn btn-primary w-full">
                      Still stuck? Show a similar solved example
                    </button>
                  ) : null}
                </div>
              </div>
              {showExample && (
                <div className="panel rise p-6">
                  <div className="eyebrow text-good">Similar example (different numbers)</div>
                  <p className="mt-1 text-lg font-semibold">{help.similarExample.problem}</p>
                  <ol className="mt-4 space-y-2">
                    {help.similarExample.steps.map((s, i) => (
                      <li key={i} className="flex gap-3 rounded-xl bg-bg-2 p-3">
                        <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-good/20 text-sm font-bold text-good">{i + 1}</span>
                        <span>{s}</span>
                      </li>
                    ))}
                  </ol>
                  <p className="mt-4 text-muted">Now try the same steps on your own problem 💪</p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
