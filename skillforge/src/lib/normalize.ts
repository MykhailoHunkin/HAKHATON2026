import type { ChainStep, DemoLesson, Lesson, QuizQuestion } from "./types";

const tokens = (s: string) =>
  new Set(
    s
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length > 3)
      .map((w) => w.slice(0, 5)),
  );

export function guessStep(chain: ChainStep[], text: string) {
  const t = tokens(text);
  let best = 0;
  let bestScore = -1;
  chain.forEach((step, i) => {
    const s = tokens(`${step.title} ${step.explanation} ${step.example}`);
    let score = 0;
    t.forEach((w) => s.has(w) && score++);
    if (score > bestScore) {
      bestScore = score;
      best = i;
    }
  });
  return best;
}

export function buildHints(chain: ChainStep[], stepIndex: number, first: string): string[] {
  const step = chain[stepIndex] ?? chain[0];
  return [
    first,
    `Go back to step ${stepIndex + 1}, “${step.title}”. ${step.because}`,
    `Look at a similar case: ${step.example} Now apply the same idea to the question.`,
  ];
}

export function normalizeLesson(raw: DemoLesson | Lesson): Lesson {
  const quiz: QuizQuestion[] = raw.quiz.map((q) => {
    const anyQ = q as Partial<QuizQuestion> & { hint?: string };
    const options = q.options.slice(0, 4);
    const correctIndex = Math.min(Math.max(0, q.correctIndex), options.length - 1);
    const stepIndex =
      typeof anyQ.stepIndex === "number" && anyQ.stepIndex >= 0 && anyQ.stepIndex < raw.chain.length
        ? anyQ.stepIndex
        : guessStep(raw.chain, `${q.question} ${q.explanation}`);
    const hints =
      Array.isArray(anyQ.hints) && anyQ.hints.length >= 3
        ? anyQ.hints.slice(0, 3)
        : buildHints(raw.chain, stepIndex, anyQ.hint ?? anyQ.hints?.[0] ?? "Re-read the question slowly. What is it really asking?");
    return { question: q.question, options, correctIndex, hints, stepIndex, explanation: q.explanation };
  });
  const traps =
    raw.traps && raw.traps.length
      ? raw.traps
      : raw.quiz.slice(0, 3).map((q) => q.explanation);
  return { ...(raw as Lesson), quiz, traps };
}
