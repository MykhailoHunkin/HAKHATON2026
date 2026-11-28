"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import LevelPicker from "@/components/LevelPicker";
import WeekStreak from "@/components/WeekStreak";
import { useClassroom } from "@/lib/classroom";
import { buildReviewSet, dayKey, useProgress } from "@/lib/progress";
import { levelMeta, type LevelChoice } from "@/lib/types";

const FALLBACK_SUGGESTIONS = ["I don't get fractions", "Photosynthesis", "Compound interest", "Recursion", "Why is the sky blue?"];

export default function StudentHome() {
  const router = useRouter();
  const classroom = useClassroom();
  const progress = useProgress();
  const [query, setQuery] = useState("");
  const [level, setLevel] = useState<LevelChoice>("auto");
  const [demoTopics, setDemoTopics] = useState<string[] | null>(null);

  useEffect(() => {
    fetch("/api/status")
      .then((r) => r.json())
      .then((d) => d.mode === "demo" && setDemoTopics(d.demoTopics))
      .catch(() => {});
  }, []);

  const go = (q: string, l: LevelChoice = level) => {
    if (!q.trim()) return;
    router.push(`/learn?q=${encodeURIComponent(q.trim())}&level=${l}`);
  };

  const name = classroom.profile?.name ?? "";
  const assignments = classroom.assignments;
  const review = buildReviewSet(progress);
  const reviewDone = progress.reviewsDone[dayKey()] !== undefined;
  const replies = classroom.stuck.filter((s) => s.student === name && s.resolved).slice(0, 2);
  const suggestions = demoTopics ? ["I don't get fractions", ...demoTopics.slice(1)] : FALLBACK_SUGGESTIONS;
  const hour = new Date().getHours();
  const greet = hour < 12 ? "Good morning" : hour < 18 ? "Hi" : "Good evening";

  return (
    <div className="space-y-6">
      {replies.map((r) => (
        <div key={r.id} className="rise flex items-start gap-3 rounded-2xl bg-good/10 p-4 ring-1 ring-good/30">
          <span className="text-2xl">💬</span>
          <div>
            <div className="text-sm text-muted">
              Your teacher answered your question on <b className="text-text">{r.topic}</b>:
            </div>
            <div className="mt-1 font-medium">“{r.reply}”</div>
          </div>
        </div>
      ))}

      <section className="panel rise p-10">
        <div className="eyebrow text-ember-2">
          {greet}, {name} 👋
        </div>
        <h1 className="font-display mt-2 text-5xl font-extrabold">What are we learning today?</h1>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            go(query);
          }}
          className="mt-6 flex gap-3"
        >
          <div className="flex flex-1 items-center gap-3 rounded-2xl border border-line bg-bg-2 px-5 focus-within:border-ember/70">
            <span className="text-xl">🔎</span>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Type a topic or a question — e.g. “I don't get fractions”"
              className="h-14 w-full bg-transparent text-lg placeholder:text-muted/70"
              maxLength={200}
              autoFocus
            />
          </div>
          <button type="submit" disabled={!query.trim()} className="btn btn-primary h-14 px-8 text-lg">
            Explain
          </button>
        </form>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-muted">Try:</span>
            {suggestions.map((s) => (
              <button key={s} onClick={() => go(s)} className="chip !text-sm hover:border-ember/60 hover:text-text">
                {s}
              </button>
            ))}
          </div>
          <LevelPicker value={level} onChange={setLevel} />
        </div>
      </section>

      <section className="grid grid-cols-2 gap-6">
        <div className="panel rise p-7" style={{ animationDelay: "60ms" }}>
          <div className="flex items-center justify-between">
            <h2 className="font-display text-2xl font-bold">📌 From your teacher</h2>
            <span className="chip">{assignments.filter((a) => !progress.assignmentsDone[a.id]).length} to do</span>
          </div>
          {assignments.length === 0 ? (
            <p className="mt-6 rounded-xl bg-bg-2 p-5 text-muted">No assignments yet. When your teacher gives one, it shows up here.</p>
          ) : (
            <ul className="mt-5 space-y-3">
              {assignments.slice(0, 4).map((a) => {
                const done = progress.assignmentsDone[a.id];
                const due = new Date(a.due);
                const daysLeft = Math.ceil((due.getTime() - Date.now()) / 86400000);
                return (
                  <li key={a.id} className="flex items-center gap-4 rounded-2xl bg-bg-2 p-4 ring-1 ring-line">
                    <span className="grid h-12 w-12 place-items-center rounded-xl bg-panel-2 text-2xl">{a.lesson.skill.icon}</span>
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-lg font-semibold">{a.lesson.topic}</div>
                      <div className="text-sm text-muted">
                        {levelMeta(a.level).emoji} {levelMeta(a.level).label} ·{" "}
                        {done ? `done · ${done.score}%` : daysLeft <= 0 ? "due today" : `due in ${daysLeft} day${daysLeft === 1 ? "" : "s"}`}
                      </div>
                    </div>
                    {done ? (
                      <span className="chip !text-good">✓ Done</span>
                    ) : (
                      <Link href={`/learn?assignment=${a.id}`} className="btn btn-primary">
                        Start
                      </Link>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="space-y-6">
          <div className="panel rise p-7" style={{ animationDelay: "120ms" }}>
            <div className="flex items-center justify-between">
              <h2 className="font-display text-2xl font-bold">📅 Daily review</h2>
              {reviewDone && <span className="chip !text-good">✓ Done today</span>}
            </div>
            {review.length === 0 ? (
              <p className="mt-4 text-muted">Learn your first topic — tomorrow you’ll get a 5-question review so you don’t forget it.</p>
            ) : (
              <div className="mt-4 flex items-center justify-between gap-4">
                <p className="text-muted">
                  {review.length} quick questions from <b className="text-text">{[...new Set(review.map((r) => r.skill.name))].slice(0, 3).join(", ")}</b> — the
                  topics you’re starting to forget.
                </p>
                <Link href="/review" className={`btn shrink-0 ${reviewDone ? "btn-ghost" : "btn-primary"}`}>
                  {reviewDone ? "Again" : "Start · 2 min"}
                </Link>
              </div>
            )}
          </div>
          <div className="panel rise p-7" style={{ animationDelay: "180ms" }}>
            <WeekStreak />
          </div>
        </div>
      </section>

      <Link
        href="/photo"
        className="panel rise flex items-center gap-5 p-6 transition hover:border-ember/50"
        style={{ animationDelay: "240ms" }}
      >
        <span className="text-4xl">📷</span>
        <div className="flex-1">
          <div className="text-lg font-semibold">Stuck on a textbook problem?</div>
          <div className="text-muted">Upload a photo — you’ll get hints and a similar solved example, not the answer.</div>
        </div>
        <span className="btn btn-ghost">Upload photo →</span>
      </Link>
    </div>
  );
}
