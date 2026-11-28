import { findDemoLesson } from "./demo";
import type { Classroom } from "./classroom";
import { accuracy, dayKey, levelInfo, skillId, streaks, type Progress } from "./progress";

export const CLASS_TOPICS = ["Fractions", "Photosynthesis", "Compound Interest", "Recursion"];

const NAMES = [
  ["Adam", "🦊"], ["Bella", "🐱"], ["Chris", "🐼"], ["Dana", "🦄"], ["Eva", "🐸"], ["Filip", "🐯"], ["Greta", "🐨"],
  ["Hugo", "🦁"], ["Ivy", "🐰"], ["Jakub", "🐻"], ["Kira", "🦋"], ["Leo", "🐶"], ["Maya", "🐧"], ["Nikola", "🐙"],
  ["Olivia", "🦉"], ["Petra", "🐢"], ["Quinn", "🐬"], ["Rita", "🦩"], ["Sam", "🐲"], ["Tina", "🐝"], ["Umar", "🦓"],
  ["Vera", "🐳"], ["Will", "🦔"], ["Xenia", "🐞"], ["Yuri", "🦖"],
] as const;

const HARD_STEP: Record<string, number> = { Fractions: 2, Photosynthesis: 2, "Compound Interest": 2, Recursion: 1 };
const DIFFICULTY: Record<string, number> = { Fractions: -6, Photosynthesis: 2, "Compound Interest": -2, Recursion: -12 };

export type Flag = "help" | "ready" | "inactive";

export interface StudentRow {
  id: string;
  name: string;
  avatar: string;
  isYou: boolean;
  scores: Record<string, number | null>;
  prev: Record<string, number | null>;
  overall: number;
  overallPrev: number;
  dynamics: number;
  hintsPerQ: number;
  lastActiveDays: number;
  streak: number;
  xp: number;
  percentile: number;
  topicPercentile: Record<string, number | null>;
  flags: Flag[];
}

export interface MistakeRecord {
  student: string;
  topic: string;
  stepIndex: number;
  stepTitle: string;
  question: string;
  chosen: string;
}

function rng(seed: number) {
  let s = seed;
  return () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280;
  };
}

const clamp = (n: number, lo = 0, hi = 100) => Math.max(lo, Math.min(hi, Math.round(n)));
const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);

interface DemoStudent {
  row: Omit<StudentRow, "percentile" | "topicPercentile" | "flags" | "overall" | "overallPrev" | "dynamics">;
  mistakes: MistakeRecord[];
}

let demoCache: DemoStudent[] | null = null;

function buildDemoClass(): DemoStudent[] {
  if (demoCache) return demoCache;
  const rand = rng(42);
  const lessons = Object.fromEntries(CLASS_TOPICS.map((t) => [t, findDemoLesson(t, "intermediate")!]));
  demoCache = NAMES.map(([name, avatar], i) => {
    const ability = 0.5 + rand() * 0.48;
    const scores: Record<string, number | null> = {};
    const prev: Record<string, number | null> = {};
    const mistakes: MistakeRecord[] = [];
    for (const topic of CLASS_TOPICS) {
      const started = topic === "Fractions" || rand() > 0.2;
      if (!started) {
        scores[topic] = null;
        prev[topic] = null;
        continue;
      }
      const score = clamp(ability * 100 + DIFFICULTY[topic] + (rand() - 0.5) * 18, 15, 99);
      const growth = Math.round(-10 + rand() * 30);
      scores[topic] = score;
      prev[topic] = clamp(score - growth, 10, 99);
      const lesson = lessons[topic];
      const count = Math.round((100 - score) / 11 + rand() * 2);
      for (let m = 0; m < count; m++) {
        const hard = HARD_STEP[topic];
        const stepIndex = rand() < 0.5 ? hard : Math.floor(rand() * lesson.chain.length);
        const qs = lesson.quiz.filter((q) => q.stepIndex === stepIndex);
        const q = qs.length ? qs[Math.floor(rand() * qs.length)] : lesson.quiz[Math.floor(rand() * lesson.quiz.length)];
        const wrong = q.options.map((_, oi) => oi).filter((oi) => oi !== q.correctIndex);
        const chosen = rand() < 0.62 ? wrong[0] : wrong[1 + Math.floor(rand() * (wrong.length - 1))];
        mistakes.push({ student: name, topic, stepIndex: q.stepIndex, stepTitle: lesson.chain[q.stepIndex].title, question: q.question, chosen: q.options[chosen] });
      }
    }
    const lastActiveDays = i % 9 === 4 ? 5 + Math.floor(rand() * 6) : Math.floor(rand() * 4);
    return {
      row: {
        id: `demo-${i}`,
        name,
        avatar,
        isYou: false,
        scores,
        prev,
        hintsPerQ: Math.max(0, Math.round(((1 - ability) * 2.4 + (rand() - 0.5) * 0.6) * 10) / 10),
        lastActiveDays,
        streak: lastActiveDays > 1 ? 0 : Math.floor(ability * 20 * rand()) + 1,
        xp: Math.round(ability * 1600 + rand() * 300),
      },
      mistakes,
    };
  });
  return demoCache;
}

function realStudent(progress: Progress, name: string): DemoStudent | null {
  const skills = Object.values(progress.skills);
  if (!skills.length) return null;
  const scores: Record<string, number | null> = {};
  const prev: Record<string, number | null> = {};
  for (const topic of CLASS_TOPICS) {
    const s = progress.skills[skillId(topic)];
    const acc = s ? accuracy(s) : null;
    scores[topic] = acc;
    const attempts = progress.attempts.filter((a) => a.skillId === skillId(topic));
    prev[topic] = attempts.length >= 2 ? attempts[0].accuracy : acc;
  }
  const days = Object.keys(progress.activity).sort();
  const last = days[days.length - 1];
  const lastActiveDays = last ? Math.max(0, Math.round((new Date(dayKey()).getTime() - new Date(last).getTime()) / 86400000)) : 99;
  const c = progress.counters;
  return {
    row: {
      id: "you",
      name,
      avatar: "🧑‍🎓",
      isYou: true,
      scores,
      prev,
      hintsPerQ: c.questionsAnswered ? Math.round((c.hintsUsed / c.questionsAnswered) * 10) / 10 : 0,
      lastActiveDays,
      streak: streaks(progress).current,
      xp: skills.reduce((a, s) => a + s.xp, 0),
    },
    mistakes: progress.mistakes.map((m) => ({ student: name, topic: m.topic, stepIndex: m.stepIndex, stepTitle: m.stepTitle, question: m.question, chosen: m.chosen })),
  };
}

export function buildClassView(progress: Progress, classroom: Classroom, realName: string | null) {
  const demo = buildDemoClass();
  const real = realName ? realStudent(progress, realName) : null;
  const all = real ? [...demo, real] : demo;

  const base = all.map(({ row }) => {
    const vals = CLASS_TOPICS.map((t) => row.scores[t]).filter((v): v is number => v !== null);
    const pvals = CLASS_TOPICS.map((t) => row.prev[t]).filter((v): v is number => v !== null);
    const overall = Math.round(mean(vals));
    const overallPrev = Math.round(mean(pvals));
    return { ...row, overall, overallPrev, dynamics: overall - overallPrev };
  });

  const rows: StudentRow[] = base.map((r) => {
    const others = base.filter((o) => o.id !== r.id);
    const percentile = Math.round((others.filter((o) => o.overall < r.overall).length / Math.max(1, others.length)) * 100);
    const topicPercentile: Record<string, number | null> = {};
    for (const t of CLASS_TOPICS) {
      const mine = r.scores[t];
      if (mine === null) {
        topicPercentile[t] = null;
        continue;
      }
      const peers = others.map((o) => o.scores[t]).filter((v): v is number => v !== null);
      topicPercentile[t] = Math.round((peers.filter((v) => v < mine).length / Math.max(1, peers.length)) * 100);
    }
    const flags: Flag[] = [];
    if (r.overall < 55 || r.dynamics <= -8) flags.push("help");
    if (r.overall >= 85 && r.hintsPerQ < 0.7) flags.push("ready");
    if (r.lastActiveDays >= 5) flags.push("inactive");
    return { ...r, percentile, topicPercentile, flags };
  });

  const mistakes = all.flatMap((s) => s.mistakes);

  const assignments = classroom.assignments.map((a) => {
    const done = demo.filter((_, i) => (i * 7 + a.id.charCodeAt(0)) % 10 < 6).length + (real && progress.assignmentsDone[a.id] ? 1 : 0);
    return { assignment: a, done, total: rows.length, youDone: Boolean(progress.assignmentsDone[a.id]) };
  });

  return { rows, mistakes, assignments };
}

export function topicBreakdown(topic: string, mistakes: MistakeRecord[], rows: StudentRow[]) {
  const lesson = findDemoLesson(topic, "intermediate");
  const list = mistakes.filter((m) => m.topic === topic);
  const stepNames = lesson ? lesson.chain.map((c) => c.title) : [...new Set(list.map((m) => m.stepTitle))];
  const steps = stepNames.map((title, i) => ({
    step: `${i + 1}. ${title}`,
    title,
    count: list.filter((m) => (lesson ? m.stepIndex === i : m.stepTitle === title)).length,
  }));
  const total = Math.max(1, list.length);
  const hardest = [...steps].sort((a, b) => b.count - a.count)[0];
  const byQuestion = new Map<string, Map<string, number>>();
  for (const m of list) {
    const q = byQuestion.get(m.question) ?? new Map<string, number>();
    q.set(m.chosen, (q.get(m.chosen) ?? 0) + 1);
    byQuestion.set(m.question, q);
  }
  const wrong = [...byQuestion.entries()]
    .map(([question, answers]) => {
      const qTotal = [...answers.values()].reduce((a, b) => a + b, 0);
      const [answer, count] = [...answers.entries()].sort((a, b) => b[1] - a[1])[0];
      return { question, answer, count, qTotal, pct: Math.round((count / qTotal) * 100) };
    })
    .sort((a, b) => b.qTotal - a.qTotal);
  const scored = rows.filter((r) => r.scores[topic] !== null);
  const avg = Math.round(mean(scored.map((r) => r.scores[topic] as number)));
  return {
    steps,
    total: list.length,
    hardest: hardest ? { ...hardest, pct: Math.round((hardest.count / total) * 100) } : null,
    wrong,
    avg,
    started: scored.length,
  };
}

export function levelOf(xp: number) {
  return levelInfo(xp).level;
}
