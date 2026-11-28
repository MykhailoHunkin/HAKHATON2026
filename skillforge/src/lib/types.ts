export type Level = "beginner" | "intermediate" | "expert";
export type LevelChoice = Level | "auto";

export const LEVELS: { id: Level; label: string; emoji: string; blurb: string }[] = [
  { id: "beginner", label: "Newbie", emoji: "🫖", blurb: "Everyday analogies, zero jargon" },
  { id: "intermediate", label: "Regular", emoji: "🙂", blurb: "Real terms, explained as we go" },
  { id: "expert", label: "Hardcore", emoji: "🔥", blurb: "Precise terminology, edge cases" },
];

export const levelMeta = (l: Level) => LEVELS.find((x) => x.id === l)!;

export interface ChainStep {
  title: string;
  explanation: string;
  because: string;
  example: string;
}

export interface KeyTerm {
  term: string;
  definition: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  correctIndex: number;
  hints: string[];
  stepIndex: number;
  explanation: string;
}

export interface OpenQuestion {
  question: string;
  keyPoints: string[];
  hint: string;
}

export interface Lesson {
  topic: string;
  level: Level;
  skill: { name: string; category: string; icon: string };
  hook: string;
  chain: ChainStep[];
  diagram: string;
  analogy: string;
  mnemonic: string;
  summary: string;
  keyTerms: KeyTerm[];
  traps: string[];
  quiz: QuizQuestion[];
  openQuestion: OpenQuestion;
}

export type DemoQuiz = Omit<QuizQuestion, "hints" | "stepIndex"> & { hint: string };
export type DemoLesson = Omit<Lesson, "quiz" | "traps"> & { quiz: DemoQuiz[]; traps?: string[] };

export interface GradeResult {
  score: number;
  verdict: "correct" | "partial" | "incorrect";
  feedback: string;
  missing: string[];
  nextHint: string;
}

export interface ExplainResponse {
  lesson: Lesson;
  mode: "live" | "demo";
  notice?: string;
}

export interface DiagnosticQuestion {
  question: string;
  options: string[];
  correctIndex: number;
  difficulty: "easy" | "hard";
}

export interface LevelDecision {
  level: Level;
  confidence: number;
  reason: string;
  diagnostic: DiagnosticQuestion[];
}

export interface ReexplainResult {
  title: string;
  explanation: string;
  example: string;
}

export interface PhotoHelp {
  problem: string;
  concept: string;
  hints: string[];
  similarExample: { problem: string; steps: string[] };
}

export interface TeacherSummary {
  headline: string;
  insights: string[];
  actions: string[];
}
