"use client";

import { LEVELS, type LevelChoice } from "@/lib/types";

export default function LevelPicker({ value, onChange }: { value: LevelChoice; onChange: (v: LevelChoice) => void }) {
  const options: { id: LevelChoice; label: string; emoji: string; blurb: string }[] = [
    { id: "auto", label: "Auto", emoji: "🤖", blurb: "The AI picks the right depth for you" },
    ...LEVELS,
  ];
  return (
    <div className="flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
      {options.map((l) => (
        <button
          type="button"
          key={l.id}
          onClick={() => onChange(l.id)}
          title={l.blurb}
          className={`whitespace-nowrap rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
            value === l.id ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"
          }`}
        >
          {l.emoji} {l.label}
        </button>
      ))}
    </div>
  );
}
