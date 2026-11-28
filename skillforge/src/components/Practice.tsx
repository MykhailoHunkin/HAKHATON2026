"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import VoiceButton from "./VoiceButton";
import { addStuck, useClassroom } from "@/lib/classroom";
import {
  levelInfo,
  recordOpenAnswer,
  recordPracticeDone,
  recordQuizResult,
  recordWrongAnswer,
  skillId,
  useProgress,
} from "@/lib/progress";
import { levelMeta, type GradeResult, type Lesson, type Level } from "@/lib/types";

type Stage = { kind: "quiz"; index: number } | { kind: "open" } | { kind: "done" };

const HINT_LABELS = ["Think about it", "Look back", "Similar example"];

export default function Practice({
  lesson,
  assignmentId,
  onSuggestLevel,
  onReviewStep,
}: {
  lesson: Lesson;
  assignmentId?: string;
  onSuggestLevel: (l: Level, why?: string) => void;
  onReviewStep: (i: number) => void;
}) {
  const progress = useProgress();
  const classroom = useClassroom();
  const id = skillId(lesson.skill.name);
  const skill = progress.skills[id];
  const startLevel = useRef<number | null>(null);
  if (startLevel.current === null && skill) startLevel.current = levelInfo(skill.xp).level;

  const [stage, setStage] = useState<Stage>({ kind: "quiz", index: 0 });
  const [wrong, setWrong] = useState<Set<number>>(new Set());
  const [hintsShown, setHintsShown] = useState(0);
  const [solved, setSolved] = useState(false);
  const [firstTry, setFirstTry] = useState(0);
  const [hintsTotal, setHintsTotal] = useState(0);
  const [struggleStreak, setStruggleStreak] = useState(0);
  const [gained, setGained] = useState(0);
  const [toast, setToast] = useState<string | null>(null);
  const [stuckOpen, setStuckOpen] = useState(false);
  const [stuckMsg, setStuckMsg] = useState("");
  const [stuckSent, setStuckSent] = useState(false);
  const [dismissedSimpler, setDismissedSimpler] = useState(false);

  const [answer, setAnswer] = useState("");
  const [usedVoice, setUsedVoice] = useState(false);
  const [grading, setGrading] = useState(false);
  const [grade, setGrade] = useState<GradeResult | null>(null);
  const [bestOpen, setBestOpen] = useState(0);
  const [gradeError, setGradeError] = useState<string | null>(null);

  const flash = (text: string) => {
    setToast(text);
    setTimeout(() => setToast(null), 1500);
  };

  const q = stage.kind === "quiz" ? lesson.quiz[stage.index] : null;
  const allHints = hintsShown >= 3;
  const canAskTeacher = allHints && wrong.size >= 1 && !solved;
  const lowerLevel: Level | null = lesson.level === "expert" ? "intermediate" : lesson.level === "intermediate" ? "beginner" : null;
  const higherLevel: Level | null = lesson.level === "beginner" ? "intermediate" : lesson.level === "intermediate" ? "expert" : null;

  const pick = (oi: number) => {
    if (!q || solved || wrong.has(oi) || stage.kind !== "quiz") return;
    if (oi === q.correctIndex) {
      const xp = recordQuizResult(lesson, { hintsUsed: hintsShown, wrongTries: wrong.size });
      if (wrong.size === 0 && hintsShown === 0) setFirstTry((n) => n + 1);
      setStruggleStreak((s) => (wrong.size >= 2 || hintsShown >= 3 ? s + 1 : 0));
      setHintsTotal((h) => h + hintsShown);
      setGained((g) => g + xp);
      setSolved(true);
      flash(`+${xp} XP`);
    } else {
      recordWrongAnswer(lesson, stage.index, oi);
      setWrong((s) => new Set(s).add(oi));
    }
  };

  const resetQuestion = () => {
    setWrong(new Set());
    setHintsShown(0);
    setSolved(false);
    setStuckOpen(false);
    setStuckMsg("");
    setStuckSent(false);
  };

  const next = () => {
    if (stage.kind !== "quiz") return;
    resetQuestion();
    if (stage.index + 1 < lesson.quiz.length) setStage({ kind: "quiz", index: stage.index + 1 });
    else setStage({ kind: "open" });
  };

  const skip = () => {
    if (stage.kind !== "quiz") return;
    recordQuizResult(lesson, { hintsUsed: hintsShown, wrongTries: wrong.size, skipped: true });
    setHintsTotal((h) => h + hintsShown);
    setStruggleStreak((s) => s + 1);
    next();
  };

  const sendStuck = () => {
    if (!q) return;
    addStuck({
      student: classroom.profile?.name ?? "Student",
      topic: lesson.skill.name,
      question: q.question,
      stepTitle: lesson.chain[q.stepIndex]?.title ?? "",
      hintsUsed: hintsShown,
      message: stuckMsg.trim(),
    });
    setStuckSent(true);
  };

  const submitOpen = async () => {
    setGrading(true);
    setGradeError(null);
    try {
      const res = await fetch("/api/grade", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: lesson.openQuestion.question,
          keyPoints: lesson.openQuestion.keyPoints,
          hint: lesson.openQuestion.hint,
          answer,
          level: lesson.level,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Grading failed");
      const result: GradeResult = data.result;
      setGrade(result);
      if (result.score > bestOpen) {
        const xp = recordOpenAnswer(lesson, result.score, bestOpen, usedVoice);
        setBestOpen(result.score);
        if (xp > 0) {
          setGained((g) => g + xp);
          flash(`+${xp} XP`);
        }
      }
    } catch (e) {
      setGradeError(e instanceof Error ? e.message : "Grading failed");
    } finally {
      setGrading(false);
    }
  };

  const finish = () => {
    const acc = Math.round(((firstTry / lesson.quiz.length) * 0.6 + (bestOpen / 100) * 0.4) * 100);
    recordPracticeDone(lesson, acc, hintsTotal, assignmentId);
    setStage({ kind: "done" });
  };

  const total = lesson.quiz.length + 1;
  const position = stage.kind === "quiz" ? stage.index : stage.kind === "open" ? lesson.quiz.length : total;
  const showSimpler = struggleStreak >= 2 && lowerLevel && !dismissedSimpler && stage.kind !== "done";

  return (
    <section className="relative">
      {toast && (
        <div className="pop fixed right-10 top-8 z-40 rounded-full bg-good/15 px-4 py-2 text-lg font-bold text-good ring-1 ring-good/40 backdrop-blur">{toast}</div>
      )}

      <div className="panel mb-4 flex items-center gap-4 px-6 py-4">
        <div className="eyebrow">Check yourself</div>
        <div className="flex flex-1 gap-1.5">
          {Array.from({ length: total }).map((_, i) => (
            <span key={i} className={`h-2 flex-1 rounded-full ${i < position ? "bg-ember" : i === position ? "bg-ember/40" : "bg-line"}`} />
          ))}
        </div>
        <span className="chip">⚡ +{gained} XP</span>
      </div>

      {showSimpler && (
        <div className="rise mb-4 flex items-center gap-4 rounded-2xl bg-violet/10 p-4 ring-1 ring-violet/40">
          <span className="text-2xl">🤖</span>
          <span className="flex-1">This seems tricky right now. Want me to explain the whole topic in a simpler way?</span>
          <button onClick={() => onSuggestLevel(lowerLevel!, "Practice was tough, so I switched to a simpler depth.")} className="btn btn-primary">
            {levelMeta(lowerLevel!).emoji} Yes, simpler
          </button>
          <button onClick={() => setDismissedSimpler(true)} className="btn btn-ghost">
            No, I’ll keep going
          </button>
        </div>
      )}

      {stage.kind === "quiz" && q && (
        <div key={stage.index} className="rise grid grid-cols-[1fr_340px] gap-5">
          <div className="panel p-8">
            <div className="text-sm text-muted">
              Question {stage.index + 1} of {lesson.quiz.length}
            </div>
            <h3 className="font-display mt-2 text-3xl font-bold leading-snug">{q.question}</h3>
            <div className="mt-6 grid grid-cols-2 gap-3">
              {q.options.map((opt, oi) => {
                const isWrong = wrong.has(oi);
                const isRight = solved && oi === q.correctIndex;
                return (
                  <button
                    key={oi}
                    onClick={() => pick(oi)}
                    disabled={(solved && !isRight) || isWrong}
                    className={`rounded-2xl border p-5 text-left text-lg transition ${
                      isRight
                        ? "border-good bg-good/10"
                        : isWrong
                          ? "border-bad/60 bg-bad/10 text-muted line-through"
                          : "border-line bg-bg-2 hover:border-ember/60 hover:bg-panel-2"
                    } disabled:cursor-default`}
                  >
                    <span className="mr-3 inline-grid h-8 w-8 place-items-center rounded-lg bg-panel-2 font-mono text-sm text-muted">{String.fromCharCode(65 + oi)}</span>
                    {opt}
                  </button>
                );
              })}
            </div>

            {wrong.size > 0 && !solved && (
              <p className="rise mt-5 rounded-xl bg-bad/10 p-4 text-bad ring-1 ring-bad/30">
                Not this one — and that’s okay! {hintsShown < 3 ? "Open a hint on the right 👉" : "Try another option, or ask your teacher."}
              </p>
            )}

            {solved && (
              <div className="rise mt-6 flex items-center gap-4">
                <p className="flex-1 rounded-2xl bg-good/10 p-4 text-lg ring-1 ring-good/30">✅ {q.explanation}</p>
                <button onClick={next} className="btn btn-primary h-12 px-7 text-base">
                  Next →
                </button>
              </div>
            )}
          </div>

          <aside className="panel self-start p-6">
            <div className="flex items-center justify-between">
              <div className="font-display text-lg font-bold">💡 Hints</div>
              <span className="text-xs text-muted">no answers, ever</span>
            </div>
            <ol className="mt-4 space-y-3">
              {q.hints.map((h, i) => {
                const open = i < hintsShown;
                const nextUp = i === hintsShown;
                return (
                  <li key={i}>
                    {open ? (
                      <div className="rise rounded-xl border border-ember/30 bg-ember/10 p-3">
                        <div className="text-xs font-bold text-ember-2">
                          {"💡".repeat(i + 1)} {HINT_LABELS[i]}
                        </div>
                        <p className="mt-1">{h}</p>
                      </div>
                    ) : (
                      <button
                        disabled={!nextUp || solved}
                        onClick={() => setHintsShown((n) => n + 1)}
                        className={`flex w-full items-center gap-3 rounded-xl border border-dashed p-3 text-left text-sm ${
                          nextUp && !solved ? "border-ember/50 text-text hover:bg-ember/10" : "border-line text-muted opacity-50"
                        }`}
                      >
                        <span>🔒</span>
                        <span className="flex-1">
                          Hint {i + 1}: {HINT_LABELS[i]}
                        </span>
                        <span className="text-xs">−XP</span>
                      </button>
                    )}
                  </li>
                );
              })}
            </ol>
            {hintsShown >= 2 && !solved && (
              <button onClick={() => onReviewStep(q.stepIndex)} className="mt-3 w-full text-sm text-info hover:underline">
                ↩ Re-read step {q.stepIndex + 1}: {lesson.chain[q.stepIndex]?.title}
              </button>
            )}

            {canAskTeacher && (
              <div className="rise mt-5 border-t border-line pt-5">
                {stuckSent ? (
                  <div className="space-y-3">
                    <p className="rounded-xl bg-good/10 p-3 text-sm text-good ring-1 ring-good/30">✓ Sent! Your teacher will see exactly where you got stuck.</p>
                    <button onClick={skip} className="btn btn-ghost w-full">
                      Skip this question for now
                    </button>
                  </div>
                ) : stuckOpen ? (
                  <div className="space-y-2">
                    <textarea
                      value={stuckMsg}
                      onChange={(e) => setStuckMsg(e.target.value)}
                      rows={3}
                      placeholder="What confuses you? (optional)"
                      className="w-full rounded-xl border border-line bg-bg-2 p-3 text-sm focus:border-ember/70"
                    />
                    <button onClick={sendStuck} className="btn btn-primary w-full">
                      Send to my teacher
                    </button>
                  </div>
                ) : (
                  <button onClick={() => setStuckOpen(true)} className="btn btn-ghost w-full">
                    🙋 I’m stuck — ask my teacher
                  </button>
                )}
              </div>
            )}
          </aside>
        </div>
      )}

      {stage.kind === "open" && (
        <div className="panel rise p-8">
          <div className="eyebrow text-violet">Explain it in your own words</div>
          <h3 className="font-display mt-2 text-3xl font-bold leading-snug">{lesson.openQuestion.question}</h3>
          <p className="mt-2 text-muted">Type or say it out loud — the tutor checks understanding, not spelling.</p>
          <textarea
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            rows={5}
            placeholder="I think that…"
            className="mt-5 w-full resize-y rounded-2xl border border-line bg-bg-2 p-5 text-lg focus:border-ember/70"
          />
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <VoiceButton onText={(t) => setAnswer((a) => (a ? `${a} ${t}` : t))} onUsed={() => setUsedVoice(true)} />
            <button onClick={submitOpen} disabled={grading || answer.trim().length < 5} className="btn btn-primary h-12 px-6">
              {grading ? "Checking…" : grade ? "Check again" : "Check my answer"}
            </button>
            {grade ? (
              <button onClick={finish} className="btn btn-ghost h-12">
                Finish →
              </button>
            ) : (
              <button onClick={finish} className="ml-auto text-sm text-muted hover:text-text">
                Skip
              </button>
            )}
          </div>
          {gradeError && <p className="mt-3 text-bad">{gradeError}</p>}
          {grade && (
            <div className="rise mt-6 grid grid-cols-[auto_1fr] gap-6 rounded-2xl bg-bg-2 p-6 ring-1 ring-line">
              <ScoreRing score={grade.score} verdict={grade.verdict} />
              <div className="space-y-3">
                <p className="text-lg">{grade.feedback}</p>
                {grade.missing.length > 0 && (
                  <div>
                    <div className="eyebrow mb-1">Not covered yet</div>
                    <ul className="list-disc space-y-0.5 pl-5 text-muted">
                      {grade.missing.map((m) => (
                        <li key={m}>{m}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {grade.nextHint && (
                  <p className="rounded-xl border border-ember/30 bg-ember/10 p-3">
                    🤔 <b>Think about:</b> {grade.nextHint}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {stage.kind === "done" && skill && (
        <div className="panel pop flex flex-col items-center gap-5 p-10 text-center">
          <DoneContent
            gained={gained}
            firstTry={firstTry}
            total={lesson.quiz.length}
            hints={hintsTotal}
            openScore={bestOpen}
            startLevel={startLevel.current ?? 1}
            xp={skill.xp}
            name={lesson.skill.name}
            icon={lesson.skill.icon}
          />
          {firstTry === lesson.quiz.length && hintsTotal === 0 && higherLevel && (
            <div className="flex items-center gap-4 rounded-2xl bg-ember/10 p-4 ring-1 ring-ember/40">
              <span>🚀 You crushed it with zero hints! Ready for a deeper version?</span>
              <button onClick={() => onSuggestLevel(higherLevel, "You aced the practice without hints, so I'm taking you deeper.")} className="btn btn-primary">
                {levelMeta(higherLevel).emoji} Try {levelMeta(higherLevel).label}
              </button>
            </div>
          )}
          <div className="flex gap-3">
            <Link href="/" className="btn btn-ghost">
              🏠 Home
            </Link>
            <Link href="/cards" className="btn btn-ghost">
              🃏 My cards
            </Link>
          </div>
        </div>
      )}
    </section>
  );
}

function ScoreRing({ score, verdict }: { score: number; verdict: GradeResult["verdict"] }) {
  const color = verdict === "correct" ? "var(--good)" : verdict === "partial" ? "var(--ember-2)" : "var(--bad)";
  const r = 34;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative grid h-28 w-28 place-items-center">
      <svg viewBox="0 0 80 80" className="absolute inset-0 -rotate-90">
        <circle cx="40" cy="40" r={r} fill="none" stroke="var(--line)" strokeWidth="7" />
        <circle
          cx="40"
          cy="40"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - score / 100)}
          style={{ transition: "stroke-dashoffset 0.8s ease" }}
        />
      </svg>
      <div className="text-center">
        <div className="font-display text-3xl font-extrabold">{score}</div>
        <div className="text-[10px] uppercase tracking-wider text-muted">{verdict}</div>
      </div>
    </div>
  );
}

function DoneContent(props: {
  gained: number;
  firstTry: number;
  total: number;
  hints: number;
  openScore: number;
  startLevel: number;
  xp: number;
  name: string;
  icon: string;
}) {
  const info = levelInfo(props.xp);
  const leveledUp = info.level > props.startLevel;
  return (
    <>
      <div className="text-6xl">{leveledUp ? "🎉" : "🏁"}</div>
      <h3 className="font-display text-4xl font-extrabold">
        {leveledUp ? (
          <>
            {props.icon} {props.name} reached <span className="ember-text">level {info.level}</span>!
          </>
        ) : (
          "Nice work!"
        )}
      </h3>
      <div className="flex flex-wrap justify-center gap-2">
        <span className="chip !text-base">⚡ +{props.gained} XP</span>
        <span className="chip !text-base">
          🎯 {props.firstTry}/{props.total} first try
        </span>
        <span className="chip !text-base">💡 {props.hints} hints</span>
        <span className="chip !text-base">✍️ {props.openScore}/100 explanation</span>
      </div>
      <div className="w-full max-w-md">
        <div className="mb-1 flex justify-between text-sm text-muted">
          <span>
            {props.icon} {props.name} · Lv {info.level}
          </span>
          <span>{info.toNext > 0 ? `${info.toNext} XP to next level` : "Max level"}</span>
        </div>
        <div className="h-3 overflow-hidden rounded-full bg-line">
          <div className="h-full rounded-full bg-gradient-to-r from-ember-2 to-ember" style={{ width: `${info.pct}%` }} />
        </div>
      </div>
    </>
  );
}
