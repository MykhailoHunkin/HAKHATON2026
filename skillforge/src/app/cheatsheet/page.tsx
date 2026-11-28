"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useProgress } from "@/lib/progress";
import { levelMeta } from "@/lib/types";

export default function CheatSheetPage() {
  return (
    <Suspense>
      <Sheet />
    </Suspense>
  );
}

function Sheet() {
  const params = useSearchParams();
  const progress = useProgress();
  const id = params.get("skill") ?? "";
  const lesson = progress.lessons[id];

  if (!lesson) {
    return (
      <div className="panel mx-auto mt-10 max-w-2xl p-12 text-center">
        <div className="text-6xl">📝</div>
        <p className="mt-4 text-lg">Open a lesson on this topic first — then its cheat sheet appears here.</p>
        <Link href="/cards" className="btn btn-primary mt-6">
          ← My cards
        </Link>
      </div>
    );
  }

  const meta = levelMeta(lesson.level);

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div className="flex items-center justify-between print:hidden">
        <Link href="/cards" className="text-muted hover:text-text">
          ← My cards
        </Link>
        <button onClick={() => window.print()} className="btn btn-ghost">
          🖨️ Print / save as PDF
        </button>
      </div>

      <article className="panel p-10">
        <header className="flex items-center gap-4 border-b border-line pb-5">
          <span className="text-5xl">{lesson.skill.icon}</span>
          <div className="flex-1">
            <div className="eyebrow">Cheat sheet · before the test</div>
            <h1 className="font-display text-4xl font-extrabold">{lesson.topic}</h1>
          </div>
          <span className="chip">
            {meta.emoji} {meta.label}
          </span>
        </header>

        <p className="font-display mt-6 text-2xl font-bold leading-snug">“{lesson.summary}”</p>

        <div className="mt-8 grid grid-cols-2 gap-8">
          <section>
            <h2 className="eyebrow mb-3 text-ember-2">The chain in short</h2>
            <ol className="space-y-2">
              {lesson.chain.map((s, i) => (
                <li key={i} className="flex gap-3">
                  <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-ember/20 text-sm font-bold text-ember-2">{i + 1}</span>
                  <span>
                    <b>{s.title}.</b> <span className="text-muted">{s.example}</span>
                  </span>
                </li>
              ))}
            </ol>
          </section>
          <section>
            <h2 className="eyebrow mb-3 text-info">Key words</h2>
            <dl className="space-y-2">
              {lesson.keyTerms.map((t) => (
                <div key={t.term}>
                  <dt className="inline font-semibold">{t.term}: </dt>
                  <dd className="inline text-muted">{t.definition}</dd>
                </div>
              ))}
            </dl>
          </section>
        </div>

        <div className="mt-8 grid grid-cols-2 gap-8">
          <section className="rounded-2xl bg-bad/10 p-5 ring-1 ring-bad/30">
            <h2 className="eyebrow mb-3 text-bad">⚠️ Common traps</h2>
            <ul className="list-disc space-y-1.5 pl-5">
              {lesson.traps.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </section>
          <section className="rounded-2xl bg-violet/10 p-5 ring-1 ring-violet/30">
            <h2 className="eyebrow mb-3 text-violet">🪝 Remember it</h2>
            <p className="font-display text-xl font-bold">{lesson.mnemonic}</p>
            <p className="mt-3 text-muted">{lesson.analogy}</p>
          </section>
        </div>
      </article>
    </div>
  );
}
