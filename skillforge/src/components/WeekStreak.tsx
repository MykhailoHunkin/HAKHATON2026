"use client";

import { freezesLeft, FREEZES_PER_WEEK, streaks, useProgress, weekDays } from "@/lib/progress";

const ICON: Record<string, string> = { active: "🔥", frozen: "❄️", missed: "·", today: "○", future: "" };

export default function WeekStreak({ compact = false }: { compact?: boolean }) {
  const p = useProgress();
  const days = weekDays(p);
  const st = streaks(p);
  const left = freezesLeft(p);
  return (
    <div>
      {!compact && (
        <div className="mb-3 flex items-end justify-between">
          <div>
            <div className="font-display text-3xl font-extrabold">
              {st.current} <span className="text-lg font-semibold text-muted">day streak</span>
            </div>
            <div className="text-sm text-muted">{st.activeToday ? "Today counts! 🎉" : "Finish 1 lesson or the daily review to keep it."}</div>
          </div>
          <div className="chip" title="A freeze saves your streak if you miss a day">
            ❄️ {left}/{FREEZES_PER_WEEK} freezes
          </div>
        </div>
      )}
      <div className="grid grid-cols-7 gap-2">
        {days.map((d) => (
          <div key={d.key} className="text-center">
            <div
              className={`grid h-11 place-items-center rounded-xl text-xl ${
                d.state === "active"
                  ? "bg-ember/20 ring-1 ring-ember/60"
                  : d.state === "frozen"
                    ? "bg-info/15 ring-1 ring-info/50"
                    : d.state === "today"
                      ? "bg-bg-2 ring-2 ring-dashed ring-ember/50"
                      : "bg-bg-2 text-muted ring-1 ring-line"
              }`}
            >
              {ICON[d.state]}
            </div>
            <div className="mt-1 text-xs text-muted">{d.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
