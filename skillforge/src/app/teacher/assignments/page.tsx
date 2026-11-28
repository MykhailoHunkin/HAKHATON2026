"use client";

import { useEffect, useMemo, useState } from "react";
import { addAssignment, removeAssignment, useClassroom } from "@/lib/classroom";
import { useProgress } from "@/lib/progress";
import { buildClassView } from "@/lib/teacher";
import { LEVELS, levelMeta, type ExplainResponse, type Lesson, type Level } from "@/lib/types";

const inDays = (n: number) => {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
};

export default function AssignmentsPage() {
  const classroom = useClassroom();
  const progress = useProgress();
  const view = useMemo(() => buildClassView(progress, classroom, classroom.lastStudent), [progress, classroom]);
  const [topic, setTopic] = useState("");
  const [level, setLevel] = useState<Level>("intermediate");
  const [due, setDue] = useState(inDays(3));
  const [allowSheet, setAllowSheet] = useState(true);
  const [draft, setDraft] = useState<Lesson | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [published, setPublished] = useState(false);
  const [demoTopics, setDemoTopics] = useState<string[] | null>(null);

  useEffect(() => {
    fetch("/api/status")
      .then((r) => r.json())
      .then((d) => d.mode === "demo" && setDemoTopics(d.demoTopics))
      .catch(() => {});
  }, []);

  const generate = async () => {
    setLoading(true);
    setError(null);
    setPublished(false);
    try {
      const res = await fetch("/api/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, level }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || "Could not generate");
      setDraft((d as ExplainResponse).lesson);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not generate");
    } finally {
      setLoading(false);
    }
  };

  const editQuestion = (qi: number, patch: { question?: string; option?: [number, string]; correct?: number }) => {
    if (!draft) return;
    const quiz = draft.quiz.map((q, i) => {
      if (i !== qi) return q;
      const options = [...q.options];
      if (patch.option) options[patch.option[0]] = patch.option[1];
      return { ...q, question: patch.question ?? q.question, options, correctIndex: patch.correct ?? q.correctIndex };
    });
    setDraft({ ...draft, quiz });
  };

  const publish = () => {
    if (!draft) return;
    addAssignment({ topic: draft.topic, level, due, allowCheatSheet: allowSheet, lesson: draft });
    setDraft(null);
    setTopic("");
    setPublished(true);
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-5xl font-extrabold">📌 Assignments</h1>
        <p className="mt-2 text-lg text-muted">Pick a topic — the AI builds the lesson and practice. Review the questions, then send it to the class.</p>
      </header>

      <section className="panel p-7">
        <h2 className="font-display text-2xl font-bold">New assignment</h2>
        <div className="mt-5 grid grid-cols-[1fr_auto] gap-4">
          <label>
            <span className="text-sm font-semibold">Topic</span>
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Adding fractions"
              className="mt-1 h-12 w-full rounded-xl border border-line bg-bg-2 px-4 text-lg focus:border-ember/70"
            />
            {demoTopics && <span className="mt-1 block text-xs text-muted">Demo mode topics: {demoTopics.join(", ")}</span>}
          </label>
          <label>
            <span className="text-sm font-semibold">Due date</span>
            <input type="date" value={due} onChange={(e) => setDue(e.target.value)} className="mt-1 h-12 rounded-xl border border-line bg-bg-2 px-4 focus:border-ember/70" />
          </label>
        </div>
        <div className="mt-4 flex items-center gap-6">
          <div>
            <span className="text-sm font-semibold">Depth</span>
            <div className="mt-1 flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
              {LEVELS.map((l) => (
                <button
                  key={l.id}
                  onClick={() => setLevel(l.id)}
                  className={`rounded-xl px-3.5 py-2 text-sm font-semibold ${level === l.id ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"}`}
                >
                  {l.emoji} {l.label}
                </button>
              ))}
            </div>
          </div>
          <label className="mt-5 flex cursor-pointer items-center gap-3">
            <input type="checkbox" checked={allowSheet} onChange={(e) => setAllowSheet(e.target.checked)} className="h-5 w-5 accent-[#ff7a1a]" />
            <span>📝 Allow cheat sheet</span>
          </label>
          <button onClick={generate} disabled={!topic.trim() || loading} className="btn btn-primary ml-auto mt-5 h-12 px-6">
            {loading ? "Generating…" : "✨ Generate lesson"}
          </button>
        </div>
        {error && <p className="mt-4 rounded-xl bg-bad/10 p-3 text-sm text-bad ring-1 ring-bad/30">{error}</p>}
        {published && <p className="mt-4 rounded-xl bg-good/10 p-3 text-sm text-good ring-1 ring-good/30">✓ Sent to the class! Students see it on their home screen.</p>}

        {draft && (
          <div className="rise mt-6 rounded-2xl bg-bg-2 p-6 ring-1 ring-line">
            <div className="flex items-center gap-3">
              <span className="text-3xl">{draft.skill.icon}</span>
              <div className="flex-1">
                <div className="font-display text-2xl font-bold">{draft.topic}</div>
                <div className="text-sm text-muted">
                  {draft.chain.length} steps: {draft.chain.map((c) => c.title).join(" → ")}
                </div>
              </div>
            </div>
            <h3 className="eyebrow mb-3 mt-6">Practice questions — edit anything before sending</h3>
            <div className="space-y-4">
              {draft.quiz.map((q, qi) => (
                <div key={qi} className="rounded-xl bg-panel p-4">
                  <input
                    value={q.question}
                    onChange={(e) => editQuestion(qi, { question: e.target.value })}
                    className="w-full rounded-lg border border-transparent bg-transparent px-2 py-1 text-lg font-semibold hover:border-line focus:border-ember/70"
                  />
                  <div className="mt-2 grid grid-cols-2 gap-2">
                    {q.options.map((o, oi) => (
                      <div key={oi} className={`flex items-center gap-2 rounded-lg px-2 py-1 ring-1 ${oi === q.correctIndex ? "bg-good/10 ring-good/40" : "ring-line"}`}>
                        <button onClick={() => editQuestion(qi, { correct: oi })} title="Mark as correct" className="text-sm">
                          {oi === q.correctIndex ? "✅" : "⚪"}
                        </button>
                        <input value={o} onChange={(e) => editQuestion(qi, { option: [oi, e.target.value] })} className="w-full bg-transparent py-1 focus:outline-none" />
                      </div>
                    ))}
                  </div>
                  <div className="mt-2 text-xs text-muted">
                    Tests step {q.stepIndex + 1}: {draft.chain[q.stepIndex]?.title} · 3 hints prepared
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 flex justify-end gap-3">
              <button onClick={() => setDraft(null)} className="btn btn-ghost">
                Discard
              </button>
              <button onClick={publish} className="btn btn-primary h-12 px-6">
                📤 Send to {classroom.className}
              </button>
            </div>
          </div>
        )}
      </section>

      <section className="panel p-7">
        <h2 className="font-display text-2xl font-bold">Active assignments</h2>
        {view.assignments.length === 0 ? (
          <p className="mt-4 text-muted">No assignments yet.</p>
        ) : (
          <ul className="mt-4 space-y-3">
            {view.assignments.map(({ assignment: a, done, total, youDone }) => (
              <li key={a.id} className="flex items-center gap-4 rounded-2xl bg-bg-2 p-4 ring-1 ring-line">
                <span className="text-3xl">{a.lesson.skill.icon}</span>
                <div className="flex-1">
                  <div className="text-lg font-semibold">{a.lesson.topic}</div>
                  <div className="text-sm text-muted">
                    {levelMeta(a.level).emoji} {levelMeta(a.level).label} · due {new Date(a.due).toLocaleDateString()} · cheat sheet {a.allowCheatSheet ? "on" : "off"}
                    {youDone && " · ✓ completed on this device"}
                  </div>
                </div>
                <div className="w-48">
                  <div className="mb-1 flex justify-between text-xs text-muted">
                    <span>completed</span>
                    <span>
                      {done}/{total}
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-line">
                    <div className="h-full rounded-full bg-good" style={{ width: `${(done / total) * 100}%` }} />
                  </div>
                </div>
                <button onClick={() => removeAssignment(a.id)} className="text-muted hover:text-bad" title="Delete">
                  🗑️
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
