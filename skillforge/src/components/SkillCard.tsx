"use client";

import Link from "next/link";
import { accuracy, freshness, levelInfo, MAX_LEVEL, rarity, type Rarity, type SkillState } from "@/lib/progress";

const RARITY: Record<Rarity, { ring: string; glow: string; label: string }> = {
  Common: { ring: "from-[#5b6478] to-[#3a4154]", glow: "rgba(138,147,168,0.25)", label: "text-muted" },
  Rare: { ring: "from-[#6aa8ff] to-[#3d6fd6]", glow: "rgba(106,168,255,0.35)", label: "text-info" },
  Epic: { ring: "from-[#c4a6ff] to-[#7c4dff]", glow: "rgba(167,139,250,0.4)", label: "text-violet" },
  Legendary: { ring: "from-[#ffd166] to-[#ff7a1a]", glow: "rgba(255,170,60,0.45)", label: "text-ember-2" },
  Mythic: { ring: "from-[#ff5c7a] via-[#ffb347] to-[#3ddc97]", glow: "rgba(255,92,122,0.45)", label: "text-bad" },
};

export default function SkillCard({ skill, index = 0, hasSheet = false, sticker }: { skill: SkillState; index?: number; hasSheet?: boolean; sticker?: string }) {
  const info = levelInfo(skill.xp);
  const r = rarity(info.level);
  const style = RARITY[r];
  const acc = accuracy(skill);
  const fresh = freshness(skill);
  const needsReview = fresh < 60;

  return (
    <div
      className={`rise group relative rounded-[22px] bg-gradient-to-br p-[1.5px] transition hover:-translate-y-1 ${style.ring}`}
      style={{ animationDelay: `${index * 50}ms`, boxShadow: `0 18px 40px -20px ${style.glow}` }}
    >
      <div className="relative flex h-full flex-col overflow-hidden rounded-[20.5px] bg-panel p-5">
        <div
          className="pointer-events-none absolute -right-10 -top-10 h-36 w-36 rounded-full opacity-40 blur-2xl"
          style={{ background: style.glow }}
        />
        <div className="flex items-start justify-between">
          <span className={`text-[11px] font-bold uppercase tracking-[0.16em] ${style.label}`}>{r}</span>
          <span className="flex items-center gap-1.5">
            {sticker && <span title="Sticker from your teacher" className="text-lg">{sticker}</span>}
            <span className="chip !py-0.5 text-[11px]">{skill.category}</span>
          </span>
        </div>

        <div className="mt-4 flex items-center gap-4">
          <div className="grid h-16 w-16 place-items-center rounded-2xl bg-bg-2 text-4xl ring-1 ring-line">{skill.icon}</div>
          <div className="min-w-0">
            <h3 className="font-display truncate text-xl font-extrabold">{skill.name}</h3>
            <div className="text-sm text-muted">
              Level <b className="font-display text-2xl text-text">{info.level}</b>
              <span className="text-xs"> / {MAX_LEVEL}</span>
            </div>
          </div>
        </div>

        <div className="mt-4">
          <div className="mb-1 flex justify-between text-[11px] text-muted">
            <span>{skill.xp} XP</span>
            <span>{info.level >= MAX_LEVEL ? "MAX" : `${info.toNext} to Lv ${info.level + 1}`}</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-line">
            <div className="h-full rounded-full bg-gradient-to-r from-ember-2 to-ember transition-all" style={{ width: `${info.pct}%` }} />
          </div>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-2 text-center">
          <Stat label="Accuracy" value={acc === null ? "—" : `${acc}%`} />
          <Stat label="Lessons" value={String(skill.lessons)} />
          <Stat label="Fresh" value={`${fresh}%`} tone={needsReview ? "text-bad" : "text-good"} />
        </div>

        <div className="mt-4 flex items-center justify-between gap-2">
          <div className="flex gap-1" title="Depths explored">
            {(["beginner", "intermediate", "expert"] as const).map((l, i) => (
              <span
                key={l}
                className={`grid h-6 w-6 place-items-center rounded-md text-xs ${
                  skill.levelsSeen.includes(l) ? "bg-panel-2 ring-1 ring-ember/50" : "bg-bg-2 opacity-30"
                }`}
              >
                {["🫖", "🙂", "🔥"][i]}
              </span>
            ))}
          </div>
          <div className="flex gap-1.5">
            {hasSheet && (
              <Link href={`/cheatsheet?skill=${skill.id}`} className="btn btn-ghost !px-2.5 !py-1.5 text-xs" title="Cheat sheet">
                📝
              </Link>
            )}
            <Link
              href={`/learn?q=${encodeURIComponent(skill.name)}&level=auto`}
              className={`btn !px-3 !py-1.5 text-xs ${needsReview ? "btn-primary" : "btn-ghost"}`}
            >
              {needsReview ? "⏳ Review now" : "Train"}
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <div className="rounded-xl bg-bg-2 px-2 py-2">
      <div className={`font-display text-lg font-bold ${tone ?? ""}`}>{value}</div>
      <div className="text-[10px] uppercase tracking-wider text-muted">{label}</div>
    </div>
  );
}
