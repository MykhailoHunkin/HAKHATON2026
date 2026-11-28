"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import LessonPlayer from "@/components/LessonPlayer";
import { getAssignment } from "@/lib/classroom";
import { accuracy, getProgress, levelInfo, recordLesson } from "@/lib/progress";
import { levelMeta, type DiagnosticQuestion, type ExplainResponse, type Lesson, type Level, type LevelChoice, type LevelDecision } from "@/lib/types";

type Phase = "deciding" | "diagnostic" | "loading" | "lesson" | "error";

export default function LearnPage() {
  return (
    <Suspense>
      <Learn />
    </Suspense>
  );
}

function historyFor(query: string) {
  const p = getProgress();
  const q = query.toLowerCase();
  const s = Object.values(p.skills).find((x) => q.includes(x.name.toLowerCase()) || x.name.toLowerCase().includes(q));
  if (!s) return { history: null, text: "" };
  const acc = accuracy(s);
  const level = levelInfo(s.xp).level;
  return {
    history: { level, accuracy: acc },
    text: `Skill "${s.name}": card level ${level}/10, accuracy ${acc ?? "unknown"}%, depths tried: ${s.levelsSeen.join(", ") || "none"}.`,
  };
}

function Learn() {
  const params = useSearchParams();
  const q = params.get("q") ?? "";
  const levelParam = (params.get("level") ?? "auto") as LevelChoice;
  const assignmentId = params.get("assignment") ?? undefined;

  const [phase, setPhase] = useState<Phase>("deciding");
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [reason, setReason] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [switching, setSwitching] = useState(false);
  const [diagnostic, setDiagnostic] = useState<DiagnosticQuestion[]>([]);
  const [allowCheatSheet, setAllowCheatSheet] = useState(true);
  const started = useRef("");

  const explain = useCallback(async (topic: string, level: Level, why: string | null, isSwitch = false) => {
    if (isSwitch) setSwitching(true);
    else setPhase("loading");
    setError(null);
    try {
      const res = await fetch("/api/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, level }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Something went wrong.");
        setPhase("error");
        return;
      }
      const r = data as ExplainResponse;
      setLesson(r.lesson);
      setReason(why);
      setNotice(r.notice ?? null);
      recordLesson(r.lesson);
      setPhase("lesson");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch {
      setError("Network error. Is the server running?");
      setPhase("error");
    } finally {
      setSwitching(false);
    }
  }, []);

  useEffect(() => {
    const key = `${q}|${levelParam}|${assignmentId}`;
    if (started.current === key) return;
    started.current = key;

    if (assignmentId) {
      const a = getAssignment(assignmentId);
      if (!a) {
        setError("This assignment no longer exists.");
        setPhase("error");
        return;
      }
      setLesson(a.lesson);
      setAllowCheatSheet(a.allowCheatSheet);
      setReason("Your teacher chose this depth for the assignment.");
      recordLesson(a.lesson);
      setPhase("lesson");
      return;
    }
    if (!q) {
      setError("Tell me what you want to learn on the home page.");
      setPhase("error");
      return;
    }
    if (levelParam !== "auto") {
      explain(q, levelParam, null);
      return;
    }
    (async () => {
      setPhase("deciding");
      const h = historyFor(q);
      try {
        const res = await fetch("/api/level", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: q, history: h.history, historyText: h.text }),
        });
        const d: LevelDecision = await res.json();
        if (d.confidence >= 0.6 || d.diagnostic.length < 2) {
          explain(q, d.level, d.reason);
        } else {
          setDiagnostic(d.diagnostic);
          setPhase("diagnostic");
        }
      } catch {
        explain(q, "intermediate", null);
      }
    })();
  }, [q, levelParam, assignmentId, explain]);

  const finishDiagnostic = (answers: boolean[]) => {
    const [easy, hard] = answers;
    const level: Level = easy && hard ? "expert" : easy ? "intermediate" : "beginner";
    const why =
      level === "expert"
        ? "You answered both quick-check questions correctly, so we'll go deep."
        : level === "intermediate"
          ? "You got the basic question right but the harder one wrong — perfect spot for the regular depth."
          : "The quick check showed this is new for you, so we'll start from the basics. That's totally fine!";
    explain(q, level, why);
  };

  if (phase === "lesson" && lesson) {
    return (
      <>
        {notice && <p className="mb-4 rounded-xl bg-ember/10 p-3 text-sm ring-1 ring-ember/30">{notice}</p>}
        <LessonPlayer
          key={`${lesson.topic}-${lesson.level}`}
          lesson={lesson}
          reason={reason}
          switching={switching}
          allowCheatSheet={allowCheatSheet}
          assignmentId={assignmentId}
          onChangeLevel={(l, why) => explain(assignmentId ? lesson.topic : q || lesson.topic, l, why ?? null, true)}
        />
      </>
    );
  }

  if (phase === "diagnostic") return <Diagnostic topic={q} questions={diagnostic} onDone={finishDiagnostic} />;

  if (phase === "error") {
    return (
      <div className="panel mx-auto mt-10 max-w-2xl p-10 text-center">
        <div className="text-5xl">🧭</div>
        <p className="mt-4 text-lg">{error}</p>
        <Link href="/" className="btn btn-primary mt-6">
          ← Back home
        </Link>
      </div>
    );
  }

  return (
    <div className="panel mx-auto mt-10 max-w-2xl p-12 text-center">
      <div className="text-5xl">{phase === "deciding" ? "🤖" : "⚒️"}</div>
      <p className="font-display mt-4 text-2xl font-bold">{phase === "deciding" ? "Figuring out the best depth for you…" : "Forging your lesson…"}</p>
      <p className="mt-2 text-muted">{phase === "deciding" ? "Looking at how you asked and what you already know." : "Building the logical chain step by step."}</p>
      <div className="mx-auto mt-8 max-w-md space-y-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="skeleton h-4" style={{ width: `${100 - i * 18}%` }} />
        ))}
      </div>
    </div>
  );
}

function Diagnostic({ topic, questions, onDone }: { topic: string; questions: DiagnosticQuestion[]; onDone: (a: boolean[]) => void }) {
  const [i, setI] = useState(0);
  const [answers, setAnswers] = useState<boolean[]>([]);
  const q = questions[i];
  const choose = (oi: number | null) => {
    const next = [...answers, oi === q.correctIndex];
    if (i + 1 < questions.length) {
      setAnswers(next);
      setI(i + 1);
    } else onDone(next);
  };
  return (
    <div className="mx-auto mt-6 max-w-3xl">
      <div className="panel rise p-10">
        <div className="flex items-center gap-3">
          <span className="text-3xl">🤖</span>
          <div>
            <div className="font-display text-2xl font-bold">Quick check: {i + 1} of {questions.length}</div>
            <div className="text-muted">
              Two questions so I can explain <b className="text-text">{topic}</b> at the right depth. No XP lost — guessing is fine!
            </div>
          </div>
        </div>
        <h2 key={i} className="rise font-display mt-8 text-3xl font-bold leading-snug">
          {q.question}
        </h2>
        <div className="mt-6 grid grid-cols-2 gap-3">
          {q.options.map((o, oi) => (
            <button key={oi} onClick={() => choose(oi)} className="rounded-2xl border border-line bg-bg-2 p-5 text-left text-lg transition hover:border-ember/60 hover:bg-panel-2">
              <span className="mr-3 inline-grid h-8 w-8 place-items-center rounded-lg bg-panel-2 font-mono text-sm text-muted">{String.fromCharCode(65 + oi)}</span>
              {o}
            </button>
          ))}
        </div>
        <button onClick={() => choose(null)} className="mt-5 text-muted hover:text-text">
          🤷 I have no idea
        </button>
        <div className="mt-6 flex gap-2 text-sm text-muted">
          {(["beginner", "intermediate", "expert"] as Level[]).map((l) => (
            <span key={l} className="chip">
              {levelMeta(l).emoji} {levelMeta(l).label}
            </span>
          ))}
          <span className="self-center">← I’ll pick one of these</span>
        </div>
      </div>
    </div>
  );
}
