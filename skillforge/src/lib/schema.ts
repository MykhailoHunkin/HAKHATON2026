const str = { type: "string" };
const strArr = { type: "array", items: str };

const obj = (properties: Record<string, unknown>) => ({
  type: "object",
  additionalProperties: false,
  required: Object.keys(properties),
  properties,
});

export const lessonSchema = obj({
  topic: str,
  skill: obj({ name: str, category: str, icon: str }),
  hook: str,
  chain: { type: "array", items: obj({ title: str, explanation: str, because: str, example: str }) },
  diagram: str,
  analogy: str,
  mnemonic: str,
  summary: str,
  keyTerms: { type: "array", items: obj({ term: str, definition: str }) },
  traps: strArr,
  quiz: {
    type: "array",
    items: obj({
      question: str,
      options: strArr,
      correctIndex: { type: "integer" },
      stepIndex: { type: "integer" },
      hints: strArr,
      explanation: str,
    }),
  },
  openQuestion: obj({ question: str, keyPoints: strArr, hint: str }),
});

export const gradeSchema = obj({
  score: { type: "integer" },
  verdict: { type: "string", enum: ["correct", "partial", "incorrect"] },
  feedback: str,
  missing: strArr,
  nextHint: str,
});

export const levelSchema = obj({
  level: { type: "string", enum: ["beginner", "intermediate", "expert"] },
  confidence: { type: "number" },
  reason: str,
  diagnostic: {
    type: "array",
    items: obj({
      question: str,
      options: strArr,
      correctIndex: { type: "integer" },
      difficulty: { type: "string", enum: ["easy", "hard"] },
    }),
  },
});

export const reexplainSchema = obj({ title: str, explanation: str, example: str });

export const photoSchema = obj({
  problem: str,
  concept: str,
  hints: strArr,
  similarExample: obj({ problem: str, steps: strArr }),
});

export const teacherSummarySchema = obj({ headline: str, insights: strArr, actions: strArr });
