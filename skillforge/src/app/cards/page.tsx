"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import SkillCard from "@/components/SkillCard";
import { useClassroom } from "@/lib/classroom";
import { freshness, useProgress } from "@/lib/progress";
import { loadDemoProfile } from "@/lib/seed";

type Sort = "level" | "recent" | "review";

export default function CardsPage() {
  const progress = useProgress();
  const classroom = useClassroom();
  const [sort, setSort] = useState<Sort>("level");
  const skills = Object.values(progress.skills);
  const me = classroom.profile?.name;
  const sticker = classroom.stickers.find((s) => s.student === me)?.emoji;

  const shown = useMemo(() => {
    const list = [...skills];
    if (sort === "level") list.sort((a, b) => b.xp - a.xp);
    if (sort === "recent") list.sort((a, b) => b.lastPracticed.localeCompare(a.lastPracticed));
    if (sort === "review") list.sort((a, b) => freshness(a) - freshness(b));
    return list;
  }, [skills, sort]);

  const toReview = skills.filter((s) => freshness(s) < 60).length;

  return (
    <div className="space-y-6">
      <header className="flex items-end justify-between">
        <div>
          <h1 className="font-display text-5xl font-extrabold">🃏 My cards</h1>
          <p className="mt-2 text-lg text-muted">
            {skills.length} skills
            {toReview > 0 && <span className="text-bad"> · {toReview} fading — review them!</span>}
          </p>
        </div>
        {skills.length > 0 && (
          <div className="flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
            {(
              [
                ["level", "💪 Strongest"],
                ["recent", "🕒 Recent"],
                ["review", "⏳ Needs review"],
              ] as const
            ).map(([k, l]) => (
              <button
                key={k}
                onClick={() => setSort(k)}
                className={`rounded-xl px-4 py-2 text-sm font-semibold ${sort === k ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"}`}
              >
                {l}
              </button>
            ))}
          </div>
        )}
      </header>

      {skills.length === 0 ? (
        <div className="panel flex flex-col items-center gap-4 p-14 text-center">
          <div className="text-6xl">🃏</div>
          <h2 className="font-display text-3xl font-bold">No cards yet</h2>
          <p className="max-w-md text-lg text-muted">Learn your first topic — a skill card appears and levels up as you practice.</p>
          <div className="flex gap-3">
            <Link href="/" className="btn btn-primary">
              Learn something
            </Link>
            <button onClick={loadDemoProfile} className="btn btn-ghost">
              Load demo profile
            </button>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {shown.map((s, i) => (
            <SkillCard key={s.id} skill={s} index={i} hasSheet={Boolean(progress.lessons[s.id])} sticker={i === 0 ? sticker : undefined} />
          ))}
        </div>
      )}

      <section className="panel p-6 text-muted">
        <b className="text-text">How cards level up:</b> lesson +10 XP · right answer without hints +20 · with 1 / 2 / 3 hints +15 / +10 / +5 · own-words
        explanation up to +40 · Hardcore ×1.5. Rarity: Common → Rare (Lv 4) → Epic (6) → Legendary (8) → Mythic (10). Cards fade if you don’t practice — the
        daily review keeps them fresh.
      </section>
    </div>
  );
}
