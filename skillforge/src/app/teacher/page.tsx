"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { addSticker, DEMO_CLASS_CODE, useClassroom } from "@/lib/classroom";
import { receiveSticker, useProgress } from "@/lib/progress";
import { buildClassView, CLASS_TOPICS, topicBreakdown, type Flag, type StudentRow } from "@/lib/teacher";
import type { TeacherSummary } from "@/lib/types";

const FLAG: Record<Flag, { icon: string; label: string; cls: string }> = {
  help: { icon: "⚠️", label: "Needs help", cls: "bg-bad/15 text-bad ring-bad/40" },
  ready: { icon: "🚀", label: "Ready for more", cls: "bg-good/15 text-good ring-good/40" },
  inactive: { icon: "😴", label: "Inactive 5+ days", cls: "bg-info/15 text-info ring-info/40" },
};

type SortKey = "name" | "overall" | "topic" | "dynamics" | "hints" | "active";

export default function TeacherDashboard() {
  const progress = useProgress();
  const classroom = useClassroom();
  const realName = classroom.lastStudent;
  const view = useMemo(() => buildClassView(progress, classroom, realName), [progress, classroom, realName]);
  const [topic, setTopic] = useState(CLASS_TOPICS[0]);
  const [filter, setFilter] = useState<Flag | "all">("all");
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "overall", dir: -1 });
  const [selected, setSelected] = useState<StudentRow | null>(null);
  const [summary, setSummary] = useState<TeacherSummary | null>(null);
  const [summaryFor, setSummaryFor] = useState<string | null>(null);
  const [loadingSummary, setLoadingSummary] = useState(false);

  const breakdown = useMemo(() => topicBreakdown(topic, view.mistakes, view.rows), [topic, view]);
  const rows = view.rows;
  const activeWeek = rows.filter((r) => r.lastActiveDays < 7).length;
  const needHelp = rows.filter((r) => r.flags.includes("help"));
  const openQ = classroom.stuck.filter((s) => !s.resolved).length;
  const avg = Math.round(rows.reduce((a, r) => a + r.overall, 0) / rows.length);

  const sorted = useMemo(() => {
    const list = rows.filter((r) => filter === "all" || r.flags.includes(filter));
    const val = (r: StudentRow): number | string => {
      switch (sort.key) {
        case "name":
          return r.name;
        case "overall":
          return r.overall;
        case "topic":
          return r.scores[topic] ?? -1;
        case "dynamics":
          return r.dynamics;
        case "hints":
          return r.hintsPerQ;
        case "active":
          return r.lastActiveDays;
      }
    };
    return [...list].sort((a, b) => {
      const x = val(a);
      const y = val(b);
      return (x < y ? -1 : x > y ? 1 : 0) * sort.dir;
    });
  }, [rows, filter, sort, topic]);

  const genSummary = async () => {
    setLoadingSummary(true);
    try {
      const res = await fetch("/api/teacher-summary", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          data: {
            topic,
            avgScore: breakdown.avg,
            hardestStep: breakdown.hardest?.title ?? "",
            hardestStepPct: breakdown.hardest?.pct ?? 0,
            stepMistakes: breakdown.steps.map((s) => ({ step: s.step, mistakes: s.count })),
            topWrong: breakdown.wrong[0] ? { question: breakdown.wrong[0].question, answer: breakdown.wrong[0].answer, pct: breakdown.wrong[0].pct } : null,
            needHelp: needHelp.map((r) => r.name),
            rising: rows.filter((r) => r.dynamics >= 10).map((r) => r.name),
            inactive: rows.filter((r) => r.flags.includes("inactive")).map((r) => r.name),
            students: rows.length,
          },
        }),
      });
      const d = await res.json();
      setSummary(d.summary);
      setSummaryFor(topic);
    } finally {
      setLoadingSummary(false);
    }
  };

  const th = (key: SortKey, label: string, cls = "") => (
    <th className={`cursor-pointer select-none px-3 py-3 font-semibold hover:text-text ${cls}`} onClick={() => setSort((s) => ({ key, dir: s.key === key ? ((s.dir * -1) as 1 | -1) : -1 }))}>
      {label} {sort.key === key ? (sort.dir === -1 ? "↓" : "↑") : ""}
    </th>
  );

  return (
    <div className="space-y-6">
      <header className="flex items-end justify-between">
        <div>
          <div className="eyebrow">Teacher dashboard · only you see this</div>
          <h1 className="font-display text-5xl font-extrabold">🏫 {classroom.className}</h1>
          <p className="mt-2 text-muted">
            {rows.length} students · join code <b className="font-mono text-text">{DEMO_CLASS_CODE}</b>
          </p>
        </div>
        <Link href="/teacher/assignments" className="btn btn-primary h-12 px-6">
          ＋ New assignment
        </Link>
      </header>

      <section className="grid grid-cols-4 gap-4">
        <Kpi icon="📊" label="Class average" value={`${avg}%`} sub="across all topics" />
        <Kpi icon="✅" label="Active this week" value={`${activeWeek}/${rows.length}`} sub="learned in the last 7 days" />
        <Kpi icon="⚠️" label="Need help" value={`${needHelp.length}`} sub={needHelp.slice(0, 3).map((r) => r.name).join(", ") || "nobody right now"} tone="text-bad" />
        <Kpi icon="🙋" label="Open questions" value={`${openQ}`} sub="students who got stuck" link="/teacher/questions" />
      </section>

      <section className="panel p-6">
        <div className="flex items-center justify-between gap-4">
          <div className="flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
            {CLASS_TOPICS.map((t) => (
              <button
                key={t}
                onClick={() => setTopic(t)}
                className={`rounded-xl px-4 py-2 text-sm font-semibold ${topic === t ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"}`}
              >
                {t}
              </button>
            ))}
          </div>
          <div className="text-sm text-muted">
            {breakdown.started}/{rows.length} started · average <b className="text-text">{breakdown.avg}%</b> · {breakdown.total} mistakes logged
          </div>
        </div>

        <div className="mt-6 grid grid-cols-[1.25fr_1fr] gap-6">
          <div>
            <h2 className="font-display text-xl font-bold">Where the class gets stuck</h2>
            <p className="text-sm text-muted">Mistakes per step of the logical chain</p>
            <div className="mt-3" style={{ height: Math.max(180, breakdown.steps.length * 46) }}>
              <ResponsiveContainer>
                <BarChart data={breakdown.steps} layout="vertical" margin={{ top: 0, right: 40, left: 0, bottom: 0 }} barCategoryGap={8}>
                  <CartesianGrid stroke="#262c3d" horizontal={false} />
                  <XAxis type="number" stroke="#8a93a8" fontSize={11} tickLine={false} axisLine={false} allowDecimals={false} />
                  <YAxis type="category" dataKey="step" width={210} tick={{ fill: "#e9ecf3", fontSize: 12 }} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{ background: "#1b2030", border: "1px solid #262c3d", borderRadius: 12, color: "#e9ecf3", fontSize: 12 }}
                    cursor={{ fill: "rgba(255,255,255,0.03)" }}
                    formatter={(v) => [`${v} mistakes`, "Class"]}
                  />
                  <Bar dataKey="count" radius={[0, 4, 4, 0]} label={{ position: "right", fill: "#8a93a8", fontSize: 11 }} isAnimationActive={false}>
                    {breakdown.steps.map((s) => (
                      <Cell key={s.step} fill={s.title === breakdown.hardest?.title ? "#ff7a1a" : "#5b6478"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div>
            <h2 className="font-display text-xl font-bold">Most common wrong answers</h2>
            <p className="text-sm text-muted">Shared misconceptions to discuss in class</p>
            <ul className="mt-3 space-y-3">
              {breakdown.wrong.slice(0, 3).map((w) => (
                <li key={w.question} className="rounded-2xl bg-bg-2 p-4 ring-1 ring-line">
                  <div className="text-sm text-muted">{w.question}</div>
                  <div className="mt-2 flex items-center gap-3">
                    <span className="rounded-lg bg-bad/15 px-2.5 py-1 font-mono text-sm text-bad ring-1 ring-bad/30">✗ {w.answer}</span>
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-line">
                      <div className="h-full rounded-full bg-bad/70" style={{ width: `${w.pct}%` }} />
                    </div>
                    <span className="text-sm font-semibold">{w.pct}%</span>
                  </div>
                  <div className="mt-1 text-xs text-muted">{w.qTotal} wrong answers on this question</div>
                </li>
              ))}
              {breakdown.wrong.length === 0 && <li className="text-muted">No mistakes logged yet.</li>}
            </ul>
          </div>
        </div>

        <div className="mt-6 rounded-2xl border border-violet/40 bg-violet/10 p-5">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="text-3xl">🤖</span>
              <div>
                <div className="font-display text-lg font-bold">AI summary for {topic}</div>
                <div className="text-sm text-muted">What to do in your next lesson</div>
              </div>
            </div>
            <button onClick={genSummary} disabled={loadingSummary} className="btn btn-primary">
              {loadingSummary ? "Analyzing…" : summary && summaryFor === topic ? "Refresh" : "Generate summary"}
            </button>
          </div>
          {summary && summaryFor === topic && (
            <div className="rise mt-5 space-y-4">
              <p className="font-display text-xl font-bold">{summary.headline}</p>
              <div className="grid grid-cols-2 gap-5">
                <div>
                  <div className="eyebrow mb-2">Insights</div>
                  <ul className="space-y-2">
                    {summary.insights.map((s) => (
                      <li key={s} className="rounded-xl bg-bg-2/70 p-3">
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="eyebrow mb-2">Next lesson</div>
                  <ul className="space-y-2">
                    {summary.actions.map((s, i) => (
                      <li key={s} className="flex gap-3 rounded-xl bg-bg-2/70 p-3">
                        <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-violet/30 text-xs font-bold">{i + 1}</span>
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      <section className="panel p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-display text-xl font-bold">Students</h2>
            <p className="text-sm text-muted">Ranking is visible only to you — students never see each other’s scores.</p>
          </div>
          <div className="flex gap-1 rounded-2xl bg-bg-2 p-1 ring-1 ring-line">
            {(["all", "help", "ready", "inactive"] as const).map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`rounded-xl px-3 py-1.5 text-sm font-semibold ${filter === f ? "bg-panel-2 text-text ring-1 ring-ember/60" : "text-muted hover:text-text"}`}
              >
                {f === "all" ? "All" : `${FLAG[f].icon} ${FLAG[f].label}`} {f !== "all" && <span className="text-muted">({rows.filter((r) => r.flags.includes(f)).length})</span>}
              </button>
            ))}
          </div>
        </div>
        <table className="mt-4 w-full text-left text-sm">
          <thead className="text-muted">
            <tr className="border-b border-line">
              {th("name", "Student")}
              {th("overall", "Overall")}
              <th className="px-3 py-3 font-semibold">Better than</th>
              {th("topic", topic)}
              {th("dynamics", "2 weeks")}
              {th("hints", "Hints / question")}
              {th("active", "Last active")}
              <th className="px-3 py-3 font-semibold">Flags</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr
                key={r.id}
                onClick={() => setSelected(r)}
                className={`cursor-pointer border-b border-line/60 transition hover:bg-panel-2 ${r.isYou ? "bg-ember/5" : ""}`}
              >
                <td className="px-3 py-3">
                  <span className="mr-2 text-lg">{r.avatar}</span>
                  <span className="font-semibold">{r.name}</span>
                  {r.isYou && <span className="chip ml-2 !py-0 text-[10px] !text-ember-2">this device</span>}
                </td>
                <td className="px-3 py-3">
                  <ScoreBar v={r.overall} />
                </td>
                <td className="px-3 py-3 font-semibold">{r.percentile}% of class</td>
                <td className="px-3 py-3">
                  {r.scores[topic] === null ? (
                    <span className="text-muted">not started</span>
                  ) : (
                    <span>
                      <b>{r.scores[topic]}%</b> <span className="text-xs text-muted">· top {Math.max(4, 100 - (r.topicPercentile[topic] ?? 0))}%</span>
                    </span>
                  )}
                </td>
                <td className={`px-3 py-3 font-semibold ${r.dynamics > 0 ? "text-good" : r.dynamics < 0 ? "text-bad" : "text-muted"}`}>
                  {r.dynamics > 0 ? "▲ +" : r.dynamics < 0 ? "▼ " : ""}
                  {r.dynamics}%
                </td>
                <td className={`px-3 py-3 ${r.hintsPerQ >= 1.5 ? "text-ember-2" : ""}`}>{r.hintsPerQ.toFixed(1)}</td>
                <td className="px-3 py-3 text-muted">{r.lastActiveDays === 0 ? "today" : r.lastActiveDays > 60 ? "—" : `${r.lastActiveDays}d ago`}</td>
                <td className="px-3 py-3">
                  <div className="flex gap-1">
                    {r.flags.map((f) => (
                      <span key={f} title={FLAG[f].label} className={`rounded-lg px-1.5 py-0.5 ring-1 ${FLAG[f].cls}`}>
                        {FLAG[f].icon}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {selected && <StudentDrawer row={rows.find((r) => r.id === selected.id) ?? selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function Kpi({ icon, label, value, sub, tone, link }: { icon: string; label: string; value: string; sub: string; tone?: string; link?: string }) {
  const body = (
    <div className="panel h-full p-5 transition hover:border-ember/40">
      <div className="flex items-center gap-2 text-sm text-muted">
        <span className="text-lg">{icon}</span>
        {label}
      </div>
      <div className={`font-display mt-2 text-4xl font-extrabold ${tone ?? ""}`}>{value}</div>
      <div className="mt-1 truncate text-xs text-muted">{sub}</div>
    </div>
  );
  return link ? <Link href={link}>{body}</Link> : body;
}

function ScoreBar({ v }: { v: number }) {
  const color = v >= 80 ? "bg-good" : v >= 55 ? "bg-ember-2" : "bg-bad";
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 w-20 overflow-hidden rounded-full bg-line">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${v}%` }} />
      </div>
      <b>{v}%</b>
    </div>
  );
}

const STICKERS = ["⭐", "🏅", "💡", "🚀", "💪", "🎯"];

function StudentDrawer({ row, onClose }: { row: StudentRow; onClose: () => void }) {
  const classroom = useClassroom();
  const [emoji, setEmoji] = useState("⭐");
  const [note, setNote] = useState("");
  const [sent, setSent] = useState(false);
  const given = classroom.stickers.filter((s) => s.student === row.name);

  const give = () => {
    addSticker({ student: row.name, emoji, note: note.trim() || "Great work!" });
    if (row.isYou) receiveSticker();
    setSent(true);
    setNote("");
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/50 backdrop-blur-sm" onClick={onClose}>
      <aside className="rise h-full w-[480px] overflow-y-auto border-l border-line bg-bg-2 p-8" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-4">
            <span className="grid h-16 w-16 place-items-center rounded-2xl bg-panel text-4xl">{row.avatar}</span>
            <div>
              <h2 className="font-display text-3xl font-extrabold">{row.name}</h2>
              <div className="text-muted">
                Better than <b className="text-text">{row.percentile}%</b> of the class
              </div>
            </div>
          </div>
          <button onClick={onClose} className="text-xl text-muted hover:text-text">
            ✕
          </button>
        </div>

        <div className="mt-5 flex flex-wrap gap-2">
          {row.flags.map((f) => (
            <span key={f} className={`rounded-full px-3 py-1 text-sm ring-1 ${FLAG[f].cls}`}>
              {FLAG[f].icon} {FLAG[f].label}
            </span>
          ))}
        </div>

        <div className="mt-6 grid grid-cols-3 gap-3 text-center">
          <Mini label="Overall" value={`${row.overall}%`} />
          <Mini label="2 weeks" value={`${row.dynamics > 0 ? "+" : ""}${row.dynamics}%`} tone={row.dynamics > 0 ? "text-good" : row.dynamics < 0 ? "text-bad" : ""} />
          <Mini label="Hints / q" value={row.hintsPerQ.toFixed(1)} />
          <Mini label="Streak" value={`🔥 ${row.streak}`} />
          <Mini label="XP" value={`${row.xp}`} />
          <Mini label="Last active" value={row.lastActiveDays === 0 ? "today" : `${row.lastActiveDays}d`} />
        </div>

        <h3 className="eyebrow mb-3 mt-8">By topic</h3>
        <ul className="space-y-3">
          {CLASS_TOPICS.map((t) => {
            const v = row.scores[t];
            const prev = row.prev[t];
            return (
              <li key={t} className="rounded-xl bg-panel p-3">
                <div className="flex justify-between text-sm">
                  <span className="font-semibold">{t}</span>
                  <span className="text-muted">
                    {v === null ? "not started" : `${v}% · top ${Math.max(4, 100 - (row.topicPercentile[t] ?? 0))}%`}
                    {v !== null && prev !== null && v !== prev && <span className={v > prev ? "text-good" : "text-bad"}> ({v > prev ? "+" : ""}{v - prev})</span>}
                  </span>
                </div>
                {v !== null && (
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-line">
                    <div className={`h-full rounded-full ${v >= 80 ? "bg-good" : v >= 55 ? "bg-ember-2" : "bg-bad"}`} style={{ width: `${v}%` }} />
                  </div>
                )}
              </li>
            );
          })}
        </ul>
        {row.hintsPerQ >= 1.5 && (
          <p className="mt-4 rounded-xl bg-ember/10 p-3 text-sm ring-1 ring-ember/30">
            💡 {row.name} uses many hints ({row.hintsPerQ.toFixed(1)} per question). Scores may look better than independent understanding.
          </p>
        )}

        <h3 className="eyebrow mb-3 mt-8">Give a sticker</h3>
        <div className="flex gap-2">
          {STICKERS.map((s) => (
            <button key={s} onClick={() => setEmoji(s)} className={`grid h-12 w-12 place-items-center rounded-xl text-2xl ring-1 ${emoji === s ? "bg-ember/20 ring-ember" : "bg-panel ring-line"}`}>
              {s}
            </button>
          ))}
        </div>
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Short note, e.g. “Great progress in fractions!”"
          className="mt-3 h-11 w-full rounded-xl border border-line bg-panel px-3 focus:border-ember/70"
        />
        <button onClick={give} className="btn btn-primary mt-3 w-full">
          Send {emoji} to {row.name}
        </button>
        {sent && <p className="mt-2 text-sm text-good">✓ Sent! {row.isYou ? "It appears on the student’s progress page." : ""}</p>}
        {given.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {given.map((g) => (
              <span key={g.id} className="chip" title={g.note}>
                {g.emoji} {g.note}
              </span>
            ))}
          </div>
        )}
      </aside>
    </div>
  );
}

function Mini({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <div className="rounded-xl bg-panel p-3">
      <div className={`font-display text-xl font-extrabold ${tone ?? ""}`}>{value}</div>
      <div className="text-[11px] uppercase tracking-wider text-muted">{label}</div>
    </div>
  );
}
