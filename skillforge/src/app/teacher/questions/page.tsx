"use client";

import { useState } from "react";
import { replyStuck, useClassroom, type StuckRequest } from "@/lib/classroom";

export default function QuestionsPage() {
  const classroom = useClassroom();
  const open = classroom.stuck.filter((s) => !s.resolved);
  const done = classroom.stuck.filter((s) => s.resolved);

  const byStep = new Map<string, number>();
  for (const s of classroom.stuck) byStep.set(`${s.topic} → ${s.stepTitle}`, (byStep.get(`${s.topic} → ${s.stepTitle}`) ?? 0) + 1);
  const top = [...byStep.entries()].sort((a, b) => b[1] - a[1])[0];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-5xl font-extrabold">🙋 Questions</h1>
        <p className="mt-2 text-lg text-muted">Students land here only after the AI tried all 3 hints. You see exactly where they got stuck.</p>
      </header>

      {top && (
        <div className="panel flex items-center gap-4 p-5">
          <span className="text-3xl">📍</span>
          <div>
            <div className="text-sm text-muted">Most common sticking point</div>
            <div className="text-lg font-semibold">
              {top[0]} <span className="text-muted">· {top[1]} request{top[1] === 1 ? "" : "s"}</span>
            </div>
          </div>
        </div>
      )}

      <section className="space-y-4">
        <h2 className="font-display text-2xl font-bold">Waiting for you ({open.length})</h2>
        {open.length === 0 && (
          <div className="panel p-8 text-center text-muted">
            <div className="text-4xl">🎉</div>
            <p className="mt-2">No open questions. The hints are doing their job!</p>
          </div>
        )}
        {open.map((s) => (
          <Request key={s.id} r={s} />
        ))}
      </section>

      {done.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-display text-xl font-bold text-muted">Answered ({done.length})</h2>
          {done.map((s) => (
            <div key={s.id} className="panel p-5 opacity-70">
              <div className="text-sm text-muted">
                {s.student} · {s.topic} · {s.question}
              </div>
              <div className="mt-1">
                <span className="text-good">You:</span> {s.reply}
              </div>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

function Request({ r }: { r: StuckRequest }) {
  const [reply, setReply] = useState("");
  return (
    <div className="panel rise p-6">
      <div className="flex items-start gap-4">
        <span className="grid h-12 w-12 place-items-center rounded-full bg-panel-2 text-2xl">🧑‍🎓</span>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <b className="text-lg">{r.student}</b>
            <span className="text-sm text-muted">· {new Date(r.ts).toLocaleString()}</span>
          </div>
          <div className="mt-1 flex flex-wrap gap-2">
            <span className="chip">📚 {r.topic}</span>
            <span className="chip">📍 Step: {r.stepTitle}</span>
            <span className="chip">💡 {r.hintsUsed}/3 hints used</span>
          </div>
          <p className="mt-3 rounded-xl bg-bg-2 p-3">
            <span className="text-muted">Question:</span> {r.question}
          </p>
          {r.message && <p className="mt-2 text-lg">“{r.message}”</p>}
          <div className="mt-4 flex gap-3">
            <input
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              placeholder="Write a short hint or invite them to talk after class…"
              className="h-11 flex-1 rounded-xl border border-line bg-bg-2 px-4 focus:border-ember/70"
            />
            <button onClick={() => reply.trim() && replyStuck(r.id, reply.trim())} disabled={!reply.trim()} className="btn btn-primary">
              Reply
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
