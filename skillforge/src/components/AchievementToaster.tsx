"use client";

import { useEffect, useState } from "react";
import { achievementById } from "@/lib/achievements";
import { popToast, useProgress } from "@/lib/progress";

export default function AchievementToaster() {
  const progress = useProgress();
  const [current, setCurrent] = useState<string | null>(null);

  useEffect(() => {
    if (current || progress.toastQueue.length === 0) return;
    const id = popToast();
    if (id) setCurrent(id);
  }, [progress.toastQueue, current]);

  useEffect(() => {
    if (!current) return;
    const t = setTimeout(() => setCurrent(null), 4200);
    return () => clearTimeout(t);
  }, [current]);

  const a = current ? achievementById(current) : null;
  if (!a) return null;
  return (
    <div className="pointer-events-none fixed bottom-8 right-8 z-50">
      <div className="pop flex items-center gap-4 rounded-2xl bg-panel p-4 pr-6 shadow-2xl ring-1 ring-ember/60">
        <div className="grid h-16 w-16 place-items-center rounded-2xl bg-gradient-to-br from-ember-2/30 to-ember/20 text-4xl ring-1 ring-ember/50">{a.icon}</div>
        <div>
          <div className="eyebrow text-ember-2">Achievement unlocked!</div>
          <div className="font-display text-xl font-extrabold">{a.title}</div>
          <div className="text-sm text-muted">{a.description}</div>
        </div>
        <button onClick={() => setCurrent(null)} className="pointer-events-auto ml-2 self-start text-muted hover:text-text" aria-label="Close">
          ✕
        </button>
      </div>
    </div>
  );
}
