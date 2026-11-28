import { normalizeLesson } from "../normalize";
import type {
  DemoLesson,
  DiagnosticQuestion,
  GradeResult,
  Lesson,
  LevelDecision,
  Level,
  PhotoHelp,
  ReexplainResult,
  TeacherSummary,
} from "../types";
import { compound } from "./compound";
import { fractions } from "./fractions";
import { photosynthesis } from "./photosynthesis";
import { recursion } from "./recursion";

const LIBRARY: { keys: string[]; expertKeys: string[]; lessons: Record<Level, DemoLesson> }[] = [
  {
    keys: ["fraction", "numerator", "denominator", "дроб", "zlom"],
    expertKeys: ["rational", "lcm", "mediant", "reciprocal", "decimal expansion", "equivalence class"],
    lessons: fractions,
  },
  {
    keys: ["recurs", "factorial", "call stack"],
    expertKeys: ["tail", "master theorem", "complexity", "induction", "memoiz", "stack frame"],
    lessons: recursion,
  },
  {
    keys: ["photosynth", "chlorophyll", "plant", "calvin"],
    expertKeys: ["rubisco", "calvin", "thylakoid", "z-scheme", "photorespiration", "atp", "c4"],
    lessons: photosynthesis,
  },
  {
    keys: ["compound", "interest", "apy", "rule of 72", "saving"],
    expertKeys: ["apy", "continuous", "force of interest", "present value", "fisher", "npv"],
    lessons: compound,
  },
];

export const DEMO_TOPICS = ["Fractions", "Photosynthesis", "Recursion", "Compound Interest"];

function findEntry(topic: string) {
  const t = topic.toLowerCase();
  return LIBRARY.find((entry) => entry.keys.some((k) => t.includes(k)) || entry.expertKeys.some((k) => t.includes(k)));
}

export function findDemoLesson(topic: string, level: Level): Lesson | null {
  const hit = findEntry(topic);
  return hit ? normalizeLesson(hit.lessons[level]) : null;
}

const BEGINNER_MARKERS = [
  "don't understand",
  "dont understand",
  "don't get",
  "dont get",
  "confus",
  "simple",
  "easy",
  "eli5",
  "like i'm",
  "like im",
  "for dummies",
  "what is",
  "what are",
  "help",
  "no idea",
  "never heard",
  "basics",
  "lost",
  "не понимаю",
  "не розумію",
];
const EXPERT_GENERIC = ["prove", "proof", "derive", "formal", "edge case", "complexity", "advanced", "in depth", "rigorous"];

export function heuristicLevel(
  query: string,
  history: { level: number; accuracy: number | null } | null,
): LevelDecision {
  const q = query.toLowerCase();
  const entry = findEntry(q);
  const beginner = BEGINNER_MARKERS.some((m) => q.includes(m));
  const expert = EXPERT_GENERIC.some((m) => q.includes(m)) || (entry?.expertKeys.some((k) => q.includes(k)) ?? false);
  const diagnostic = entry ? demoDiagnostic(entry.lessons) : [];

  if (beginner) {
    return { level: "beginner", confidence: 0.85, reason: "You said this feels new or confusing, so I'll start from the very basics with everyday examples.", diagnostic };
  }
  if (expert) {
    return { level: "expert", confidence: 0.8, reason: "You're already using advanced terms, so I'll go deep with precise terminology and edge cases.", diagnostic };
  }
  if (history) {
    if (history.accuracy !== null && history.accuracy >= 80 && history.level >= 4) {
      return { level: "expert", confidence: 0.75, reason: `You've reached level ${history.level} with ${history.accuracy}% accuracy here — time for the deep version.`, diagnostic };
    }
    if (history.accuracy !== null && history.accuracy < 55) {
      return { level: "beginner", confidence: 0.7, reason: `Your last practice here was ${history.accuracy}%, so let's rebuild the basics first.`, diagnostic };
    }
    return { level: "intermediate", confidence: 0.7, reason: "You've studied this before, so I'll use real terms and explain them as we go.", diagnostic };
  }
  return { level: "intermediate", confidence: 0.4, reason: "I don't know your level on this topic yet.", diagnostic };
}

function demoDiagnostic(lessons: Record<Level, DemoLesson>): DiagnosticQuestion[] {
  const easy = lessons.beginner.quiz[0];
  const hard = lessons.intermediate.quiz[0];
  return [
    { question: easy.question, options: easy.options, correctIndex: easy.correctIndex, difficulty: "easy" },
    { question: hard.question, options: hard.options, correctIndex: hard.correctIndex, difficulty: "hard" },
  ];
}

export function demoReexplain(topic: string, level: Level, stepIndex: number, attempt: number): ReexplainResult | null {
  const entry = findEntry(topic);
  if (!entry) return null;
  const order: Level[] = ["beginner", "intermediate", "expert"];
  const idx = order.indexOf(level);
  const target = order[Math.max(0, idx - attempt)];
  const lesson = entry.lessons[target];
  if (target !== level) {
    const ratio = lesson.chain.length / entry.lessons[level].chain.length;
    const s = lesson.chain[Math.min(lesson.chain.length - 1, Math.floor(stepIndex * ratio))];
    return { title: s.title, explanation: s.explanation, example: s.example };
  }
  const s = lesson.chain[Math.min(stepIndex, lesson.chain.length - 1)];
  return {
    title: s.title,
    explanation: `Think of it like this: ${lesson.analogy} In this step: ${s.explanation}`,
    example: s.example,
  };
}

const STOP = new Set(["the", "a", "an", "is", "are", "and", "or", "of", "to", "in", "on", "for", "it", "its", "as", "by", "with", "that", "this", "be", "from", "at", "then"]);

function words(s: string) {
  return s
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 2 && !STOP.has(w));
}

export function heuristicGrade(keyPoints: string[], answer: string, hint: string): GradeResult {
  const answerWords = new Set(words(answer).map((w) => w.slice(0, 5)));
  const covered: string[] = [];
  const missing: string[] = [];
  for (const point of keyPoints) {
    const pw = words(point).map((w) => w.slice(0, 5));
    const hits = pw.filter((w) => answerWords.has(w)).length;
    if (pw.length && hits / pw.length >= 0.34) covered.push(point);
    else missing.push(point);
  }
  const lengthBonus = Math.min(15, Math.floor(answer.trim().split(/\s+/).length / 3));
  const score = Math.min(100, Math.round((covered.length / Math.max(1, keyPoints.length)) * 85 + lengthBonus));
  const verdict = score >= 80 ? "correct" : score >= 40 ? "partial" : "incorrect";
  const feedback =
    verdict === "correct"
      ? "Great explanation — you covered the core ideas of the chain."
      : verdict === "partial"
        ? `Good start! You got ${covered.length} of ${keyPoints.length} key ideas. Try to connect the missing pieces.`
        : "Not quite there yet. Walk through the logical chain again and try to explain each link.";
  return { score, verdict, feedback, missing, nextHint: verdict === "correct" ? "" : hint };
}

export const DEMO_PHOTO: PhotoHelp = {
  problem: "Example from the demo: “Anna ate 1/4 of a pizza and Tom ate 2/3 of the same pizza. How much of the pizza did they eat together?”",
  concept: "Adding fractions with different denominators — you need a common denominator first.",
  hints: [
    "Are quarters and thirds the same size of slice? Can you add them directly?",
    "Find a number that both 4 and 3 divide into, and rewrite both fractions with it as the bottom number.",
    "Once both fractions have the same bottom number, add only the top numbers and keep the bottom.",
  ],
  similarExample: {
    problem: "Ben drank 1/2 of a bottle and Mia drank 1/5 of the same bottle. How much did they drink together?",
    steps: [
      "Halves and fifths are different sizes, so we need a common denominator.",
      "2 and 5 both divide into 10, so we use tenths.",
      "1/2 = 5/10 and 1/5 = 2/10.",
      "5/10 + 2/10 = 7/10.",
      "Together they drank 7/10 of the bottle.",
    ],
  },
};

export function demoTeacherSummary(data: {
  topic: string;
  hardestStep: string;
  hardestStepPct: number;
  topWrong: { question: string; answer: string; pct: number } | null;
  needHelp: string[];
  rising: string[];
  inactive: string[];
  avgScore: number;
}): TeacherSummary {
  const insights = [
    `${data.hardestStepPct}% of mistakes in ${data.topic} happen at the step “${data.hardestStep}”.`,
    data.topWrong
      ? `On “${data.topWrong.question}”, ${data.topWrong.pct}% of wrong answers chose “${data.topWrong.answer}” — a shared misconception.`
      : "No dominant wrong answer yet.",
    `${data.needHelp.length} students need help (${data.needHelp.slice(0, 3).join(", ") || "none"}); ${data.rising.length} are clearly improving (${data.rising.slice(0, 3).join(", ") || "none"}).`,
  ];
  const actions = [
    `Start the next lesson with a 5-minute recap of “${data.hardestStep}” using a visual example.`,
    data.topWrong ? `Show “${data.topWrong.answer}” on the board and let the class find why it is wrong.` : "Run a quick exit-ticket question on the hardest step.",
    data.inactive.length
      ? `Check in with ${data.inactive.slice(0, 3).join(", ")} — inactive for 5+ days.`
      : `Give students marked 🚀 a Hardcore-level assignment.`,
  ];
  return {
    headline: `Class average in ${data.topic} is ${data.avgScore}%; the main blocker is “${data.hardestStep}”.`,
    insights,
    actions,
  };
}
