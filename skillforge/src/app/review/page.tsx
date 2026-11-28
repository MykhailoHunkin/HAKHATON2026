"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { buildReviewSet, getProgress, recordReview } from "@/lib/progress";

export default function ReviewPage() {
  const set = useMemo(() => buildReviewSet(getProgress()), []);
  const [i, setI] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [hint, setHint] = useState(false);
  const [results, setResults] = useState<{ skillId: string; correct: boolean }[]>([]);
  const [done, setDone] = useState<number | null>(null);

  if (set.length === 0) {
    return (
      <div className="panel mx-auto mt-10 max-w-2xl p-12 text-center">
        <div className="text-6xl">📅</div>
        <h1 className="font-display mt-4 text-3xl font-bold">Nothing to review yet</h1>
        <p className="mt-2 text-lg text-muted">Learn a topic first — then it shows up here so you don’t forget it.</p>
        <Link href="/" className="btn btn-primary mt-6">
          Learn something
        </Link>
      </div>
    );
  }

  if (done !== null) {
    const correct = results.filter((r) => r.correct).length;
    return (
      <div className="panel pop mx-auto mt-10 max-w-2xl p-12 text-center">
        <div className="text-6xl">{correct === set.length ? "🏆" : "🧠"}</div>
        <h1 className="font-display mt-4 text-4xl font-extrabold">
          {correct} / {set.length} remembered
        </h1>
        <p className="mt-2 text-lg text-muted">+{done} XP · your streak counts today 🔥 · cards you reviewed are fresh again.</p>
        <Link href="/" className="btn btn-primary mt-6">
          🏠 Back home
        </Link>
      </div>
    );
  }

  const item = set[i];
  const right = picked === item.q.correctIndex;

  const choose = (oi: number) => {
    if (picked !== null) return;
    setPicked(oi);
    setResults((r) => [...r, { skillId: item.skillId, correct: oi === item.q.correctIndex && !hint }]);
  };

  const next = () => {
    if (i + 1 < set.length) {
      setI(i + 1);
      setPicked(null);
      setHint(false);
    } else {
      setDone(recordReview(results));
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center gap-4">
        <h1 className="font-display text-3xl font-extrabold">📅 Daily review</h1>
        <div className="flex flex-1 gap-1.5">
          {set.map((_, k) => (
            <span key={k} className={`h-2 flex-1 rounded-full ${k < i ? "bg-ember" : k === i ? "bg-ember/40" : "bg-line"}`} />
          ))}
        </div>
      </div>
      <div key={i} className="panel rise p-9">
        <div className="chip">
          {item.skill.icon} {item.skill.name}
        </div>
        <h2 className="font-display mt-4 text-3xl font-bold leading-snug">{item.q.question}</h2>
        <div className="mt-6 grid grid-cols-2 gap-3">
          {item.q.options.map((o, oi) => {
            const show = picked !== null;
            const isRight = show && oi === item.q.correctIndex;
            const isWrong = show && oi === picked && !right;
            return (
              <button
                key={oi}
                onClick={() => choose(oi)}
                className={`rounded-2xl border p-5 text-left text-lg transition ${
                  isRight ? "border-good bg-good/10" : isWrong ? "border-bad/60 bg-bad/10" : "border-line bg-bg-2 hover:border-ember/60"
                }`}
              >
                {o}
              </button>
            );
          })}
        </div>
        {picked === null && !hint && (
          <button onClick={() => setHint(true)} className="mt-5 text-muted hover:text-ember-2">
            💡 Hint
          </button>
        )}
        {hint && picked === null && <p className="rise mt-5 rounded-xl border border-ember/30 bg-ember/10 p-4">💡 {item.q.hints[0]}</p>}
        {picked !== null && (
          <div className="rise mt-6 flex items-center gap-4">
            <p className={`flex-1 rounded-2xl p-4 ring-1 ${right ? "bg-good/10 ring-good/30" : "bg-bad/10 ring-bad/30"}`}>
              {right ? "✅ " : "Not quite — "}
              {item.q.explanation}
            </p>
            <button onClick={next} className="btn btn-primary h-12 px-6">
              {i + 1 < set.length ? "Next →" : "Finish"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
