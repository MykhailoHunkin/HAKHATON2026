"use client";

import Link from "next/link";
import WeekStreak from "@/components/WeekStreak";
import { ACHIEVEMENTS } from "@/lib/achievements";
import { useClassroom } from "@/lib/classroom";
import { bestImprovement, freshness, levelInfo, resetProgress, streaks, useProgress } from "@/lib/progress";
import { loadDemoProfile } from "@/lib/seed";

export default function ProgressPage() {
  const p = useProgress();
  const classroom = useClassroom();
  const skills = Object.values(p.skills);
  const st = streaks(p);
  const totalXp = skills.reduce((a, s) => a + s.xp, 0);
  const unlocked = Object.keys(p.achievements).length;
  const better = bestImprovement(p);
  const top = [...skills].sort((a, b) => b.xp - a.xp)[0];
  const fading = skills.filter((s) => freshness(s) < 60);
  const myStickers = classroom.stickers.filter((s) => s.student === classroom.profile?.name);

  const message = better
    ? `${better.icon} You got ${better.delta}% better at ${better.name}!`
    : top
      ? `${top.icon} ${top.name} is your strongest skill — level ${levelInfo(top.xp).level}!`
      : "Every expert started with lesson one. Let’s go!";

  return (
    <div className="space-y-6">
      <header className="flex items-end justify-between">
        <h1 className="font-display text-5xl font-extrabold">🔥 My progress</h1>
        <div className="flex gap-2">
          <button onClick={loadDemoProfile} className="btn btn-ghost !py-1.5 text-xs">
            Load demo profile
          </button>
          <button onClick={() => confirm("Reset all your progress?") && resetProgress()} className="btn btn-ghost !py-1.5 text-xs text-bad">
            Reset
          </button>
        </div>
      </header>

      <section className="panel rise flex items-center gap-6 p-8">
        <div className="text-6xl">{better ? "📈" : "⭐"}</div>
        <div className="flex-1">
          <div className="font-display text-3xl font-extrabold">{message}</div>
          {fading.length > 0 && (
            <div className="mt-2 text-lg text-muted">
              {fading.length} card{fading.length === 1 ? " is" : "s are"} fading —{" "}
              <Link href="/review" className="text-ember-2 hover:underline">
                do the daily review
              </Link>{" "}
              to keep {fading.length === 1 ? "it" : "them"} fresh.
            </div>
          )}
        </div>
      </section>

      <section className="grid grid-cols-[1.3fr_1fr] gap-6">
        <div className="panel rise p-7">
          <WeekStreak />
          <div className="mt-6 grid grid-cols-3 gap-3 text-center">
            <Stat icon="🏆" value={`${st.best}`} label="best streak" />
            <Stat icon="⚡" value={`${totalXp}`} label="total XP" />
            <Stat icon="🃏" value={`${skills.length}`} label="skill cards" />
          </div>
        </div>
        <div className="panel rise p-7">
          <h2 className="font-display text-2xl font-bold">⭐ From your teacher</h2>
          {myStickers.length === 0 ? (
            <p className="mt-4 text-muted">When your teacher gives you a sticker for great work, it appears here.</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {myStickers.slice(0, 4).map((s) => (
                <li key={s.id} className="flex items-center gap-4 rounded-2xl bg-bg-2 p-4">
                  <span className="text-4xl">{s.emoji}</span>
                  <div>
                    <div className="font-semibold">{s.note || "Great work!"}</div>
                    <div className="text-sm text-muted">{new Date(s.ts).toLocaleDateString()}</div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <section className="panel rise p-7">
        <div className="flex items-end justify-between">
          <h2 className="font-display text-2xl font-bold">🏅 Achievements</h2>
          <span className="text-muted">
            {unlocked} / {ACHIEVEMENTS.length} unlocked
          </span>
        </div>
        <div className="mt-5 grid grid-cols-4 gap-4">
          {ACHIEVEMENTS.map((a) => {
            const got = p.achievements[a.id];
            return (
              <div
                key={a.id}
                className={`rounded-2xl p-5 text-center ring-1 transition ${got ? "bg-ember/10 ring-ember/40" : "bg-bg-2 opacity-50 ring-line grayscale"}`}
                title={got ? `Unlocked ${new Date(got).toLocaleDateString()}` : "Locked"}
              >
                <div className="text-4xl">{a.icon}</div>
                <div className="mt-2 font-bold">{a.title}</div>
                <div className="mt-1 text-sm text-muted">{a.description}</div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}

function Stat({ icon, value, label }: { icon: string; value: string; label: string }) {
  return (
    <div className="rounded-2xl bg-bg-2 p-4">
      <div className="text-2xl">{icon}</div>
      <div className="font-display text-2xl font-extrabold">{value}</div>
      <div className="text-xs text-muted">{label}</div>
    </div>
  );
}
