"use client";

import Link from "next/link";
import { useState } from "react";
import Mermaid from "./Mermaid";
import Practice from "./Practice";
import { skillId } from "@/lib/progress";
import { LEVELS, levelMeta, type Lesson, type Level, type ReexplainResult } from "@/lib/types";

export default function LessonPlayer({
  lesson,
  reason,
  onChangeLevel,
  switching,
  allowCheatSheet,
  assignmentId,
}: {
  lesson: Lesson;
  reason: string | null;
  onChangeLevel: (l: Level, why?: string) => void;
  switching: boolean;
  allowCheatSheet: boolean;
  assignmentId?: string;
}) {
  const n = lesson.chain.length;
  const [stage, setStage] = useState(-1);
  const [visited, setVisited] = useState(-1);
  const [extra, setExtra] = useState<Record<number, ReexplainResult[]>>({});
  const [loadingRe, setLoadingRe] = useState(false);

  const goto = (s: number) => {
    setStage(s);
    setVisited((v) => Math.max(v, s));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const notGetIt = async (i: number) => {
    const attempt = (extra[i]?.length ?? 0) + 1;
    setLoadingRe(true);
    try {
      const res = await fetch("/api/reexplain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic: lesson.topic, level: lesson.level, stepIndex: i, attempt, step: lesson.chain[i] }),
      });
      const r: ReexplainResult = await res.json();
      setExtra((e) => ({ ...e, [i]: [...(e[i] ?? []), r] }));
    } finally {
      setLoadingRe(false);
    }
  };

  const lowerLevel: Level | null = lesson.level === "expert" ? "intermediate" : lesson.level === "intermediate" ? "beginner" : null;
  const meta = levelMeta(lesson.level);
  const inPractice = stage === n + 1;

  return (
    <div className={`transition-opacity ${switching ? "pointer-events-none opacity-50" : ""}`}>
      <header className="panel rise mb-6 flex items-center gap-5 p-5">
        <div className="grid h-16 w-16 shrink-0 place-items-center rounded-2xl bg-panel-2 text-4xl ring-1 ring-line">{lesson.skill.icon}</div>
        <div className="min-w-0 flex-1">
          <div className="eyebrow">
            {lesson.skill.category} · skill card: {lesson.skill.name}
            {assignmentId && <span className="ml-2 text-ember-2">· 📌 teacher assignment</span>}
          </div>
          <h1 className="font-display truncate text-3xl font-extrabold">{lesson.topic}</h1>
        </div>
        <div className="flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
          {LEVELS.map((l) => (
            <button
              key={l.id}
              onClick={() => l.id !== lesson.level && onChangeLevel(l.id, "You switched the depth yourself.")}
              title={l.blurb}
              className={`whitespace-nowrap rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                lesson.level === l.id ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"
              }`}
            >
              {l.emoji} {l.label}
            </button>
          ))}
        </div>
      </header>

      <div className="grid grid-cols-[1fr_330px] gap-6">
        <div className="min-w-0">
          {stage === -1 && (
            <section className="panel rise p-10">
              {reason && (
                <div className="mb-6 flex items-start gap-3 rounded-2xl bg-info/10 p-4 ring-1 ring-info/30">
                  <span className="text-2xl">🤖</span>
                  <div>
                    <div className="font-semibold">
                      I picked {meta.emoji} {meta.label} for you
                    </div>
                    <div className="text-sm text-muted">{reason} You can change it anytime at the top.</div>
                  </div>
                </div>
              )}
              <div className="eyebrow text-ember-2">Why should you care?</div>
              <p className="font-display mt-3 text-3xl font-semibold leading-snug">{lesson.hook}</p>
              <p className="mt-6 text-muted">
                We’ll go through <b className="text-text">{n} steps</b>. Each one follows from the one before — so if you understand the chain, you can rebuild the
                whole topic yourself.
              </p>
              <button onClick={() => goto(0)} className="btn btn-primary mt-8 h-14 px-8 text-lg">
                Start step 1 →
              </button>
            </section>
          )}

          {stage >= 0 && stage < n && (
            <section key={stage} className="panel rise p-10">
              <div className="flex items-center gap-3">
                <span className="grid h-12 w-12 place-items-center rounded-full bg-gradient-to-br from-ember-2 to-ember text-lg font-extrabold text-[#1a0b00]">
                  {stage + 1}
                </span>
                <span className="text-sm text-muted">
                  Step {stage + 1} of {n}
                </span>
              </div>
              <p className="mt-5 text-base italic text-ember-2">↳ {lesson.chain[stage].because}</p>
              <h2 className="font-display mt-2 text-4xl font-extrabold">{lesson.chain[stage].title}</h2>
              <p className="mt-5 text-xl leading-relaxed">{lesson.chain[stage].explanation}</p>
              <div className="mt-6 rounded-2xl bg-bg-2 p-5 ring-1 ring-line">
                <div className="eyebrow text-info">Example</div>
                <p className="mt-1 text-lg">{lesson.chain[stage].example}</p>
              </div>

              {(extra[stage] ?? []).map((r, i) => (
                <div key={i} className="rise mt-5 rounded-2xl border border-violet/40 bg-violet/10 p-5">
                  <div className="eyebrow text-violet">🤔 Let me try {i === 0 ? "another way" : "even simpler"}</div>
                  <p className="mt-2 text-lg leading-relaxed">{r.explanation}</p>
                  {r.example && <p className="mt-2 text-muted">e.g. {r.example}</p>}
                </div>
              ))}

              {(extra[stage]?.length ?? 0) >= 2 && lowerLevel && (
                <div className="rise mt-5 flex items-center justify-between gap-4 rounded-2xl bg-ember/10 p-4 ring-1 ring-ember/30">
                  <span>Still tricky? I can rebuild the whole lesson in a simpler way.</span>
                  <button onClick={() => onChangeLevel(lowerLevel, "You asked for simpler explanations, so I switched to an easier depth.")} className="btn btn-primary shrink-0">
                    {levelMeta(lowerLevel).emoji} Switch to {levelMeta(lowerLevel).label}
                  </button>
                </div>
              )}

              <div className="mt-8 flex items-center gap-3">
                <button onClick={() => goto(stage - 1)} className="btn btn-ghost">
                  ← Back
                </button>
                <button onClick={() => notGetIt(stage)} disabled={loadingRe || (extra[stage]?.length ?? 0) >= 3} className="btn btn-ghost">
                  {loadingRe ? "Thinking…" : "🤔 I didn’t get it"}
                </button>
                <button onClick={() => goto(stage + 1)} className="btn btn-primary ml-auto h-12 px-7 text-base">
                  {stage === n - 1 ? "See the big picture →" : "Got it, next →"}
                </button>
              </div>
            </section>
          )}

          {stage === n && (
            <section className="rise space-y-6">
              <div className="panel p-8">
                <div className="eyebrow text-good">The big picture</div>
                <p className="font-display mt-2 text-3xl font-bold leading-snug">“{lesson.summary}”</p>
                <div className="mt-6 rounded-2xl bg-bg-2 p-5">
                  <Mermaid chart={lesson.diagram} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-6">
                <div className="panel p-6">
                  <div className="eyebrow text-info">🔗 Analogy</div>
                  <p className="mt-2 text-lg leading-relaxed">{lesson.analogy}</p>
                </div>
                <div className="panel p-6">
                  <div className="eyebrow text-violet">🪝 Memory hook</div>
                  <p className="font-display mt-2 text-2xl font-bold leading-snug">{lesson.mnemonic}</p>
                </div>
              </div>
              <div className="panel p-6">
                <div className="eyebrow mb-3">Key words</div>
                <dl className="grid grid-cols-2 gap-3">
                  {lesson.keyTerms.map((t) => (
                    <div key={t.term} className="rounded-xl bg-bg-2 px-4 py-3">
                      <dt className="font-semibold text-ember-2">{t.term}</dt>
                      <dd className="text-muted">{t.definition}</dd>
                    </div>
                  ))}
                </dl>
              </div>
              <div className="flex items-center gap-3">
                <button onClick={() => goto(n - 1)} className="btn btn-ghost">
                  ← Back
                </button>
                {allowCheatSheet ? (
                  <Link href={`/cheatsheet?skill=${skillId(lesson.skill.name)}`} className="btn btn-ghost">
                    📝 Cheat sheet
                  </Link>
                ) : (
                  <span className="chip" title="Your teacher turned off cheat sheets for this assignment">
                    📝 Cheat sheet off for this assignment
                  </span>
                )}
                <button onClick={() => goto(n + 1)} className="btn btn-primary ml-auto h-14 px-8 text-lg">
                  🎯 Check yourself →
                </button>
              </div>
            </section>
          )}

          {inPractice && (
            <Practice
              key={`${lesson.topic}-${lesson.level}`}
              lesson={lesson}
              assignmentId={assignmentId}
              onSuggestLevel={onChangeLevel}
              onReviewStep={(i) => goto(i)}
            />
          )}
        </div>

        <aside className="sticky top-8 self-start">
          <div className="panel p-5">
            <div className="eyebrow mb-4">Your path</div>
            <ol className="relative space-y-1">
              <PathItem label="Why it matters" icon="✨" active={stage === -1} done={visited >= 0} onClick={() => goto(-1)} />
              {lesson.chain.map((s, i) => (
                <PathItem
                  key={i}
                  label={s.title}
                  icon={String(i + 1)}
                  active={stage === i}
                  done={visited > i}
                  locked={visited < i}
                  onClick={() => visited >= i && goto(i)}
                  confused={(extra[i]?.length ?? 0) > 0}
                />
              ))}
              <PathItem label="Big picture" icon="🗺️" active={stage === n} done={visited > n} locked={visited < n} onClick={() => visited >= n && goto(n)} />
              <PathItem label="Check yourself" icon="🎯" active={inPractice} done={false} locked={visited < n + 1} onClick={() => visited >= n + 1 && goto(n + 1)} />
            </ol>
          </div>
        </aside>
      </div>
    </div>
  );
}

function PathItem({
  label,
  icon,
  active,
  done,
  locked,
  confused,
  onClick,
}: {
  label: string;
  icon: string;
  active: boolean;
  done: boolean;
  locked?: boolean;
  confused?: boolean;
  onClick: () => void;
}) {
  return (
    <li>
      <button
        onClick={onClick}
        disabled={locked}
        className={`flex w-full items-center gap-3 rounded-xl px-2 py-2 text-left text-sm transition ${
          active ? "bg-ember/15 ring-1 ring-ember/50" : locked ? "opacity-40" : "hover:bg-panel-2"
        }`}
      >
        <span
          className={`grid h-8 w-8 shrink-0 place-items-center rounded-full text-xs font-bold ${
            active ? "bg-gradient-to-br from-ember-2 to-ember text-[#1a0b00]" : done ? "bg-good/20 text-good" : "bg-bg-2 text-muted ring-1 ring-line"
          }`}
        >
          {done && !active ? "✓" : icon}
        </span>
        <span className={`flex-1 leading-snug ${active ? "font-semibold text-text" : "text-muted"}`}>{label}</span>
        {confused && <span title="You asked for a simpler explanation here">🤔</span>}
      </button>
    </li>
  );
}
