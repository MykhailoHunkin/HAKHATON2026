import { NextResponse } from "next/server";
import { hasApiKey, structuredCall } from "@/lib/claude";
import { heuristicGrade } from "@/lib/demo";
import { GRADER_SYSTEM_PROMPT, gradeUserPrompt } from "@/lib/prompt";
import { gradeSchema } from "@/lib/schema";
import type { GradeResult, Level } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const question = String(body.question ?? "").slice(0, 1000);
  const answer = String(body.answer ?? "").slice(0, 4000);
  const hint = String(body.hint ?? "");
  const level = (body.level ?? "intermediate") as Level;
  const keyPoints: string[] = Array.isArray(body.keyPoints) ? body.keyPoints.map(String).slice(0, 8) : [];

  if (!answer.trim()) {
    return NextResponse.json({ error: "Write an answer first." }, { status: 400 });
  }

  if (!hasApiKey()) {
    return NextResponse.json({ result: heuristicGrade(keyPoints, answer, hint), mode: "demo" });
  }

  try {
    const result = await structuredCall<GradeResult>({
      system: GRADER_SYSTEM_PROMPT,
      user: gradeUserPrompt(question, keyPoints, answer, level),
      schema: gradeSchema,
      effort: "low",
      maxTokens: 4000,
    });
    result.score = Math.max(0, Math.min(100, result.score));
    return NextResponse.json({ result, mode: "live" });
  } catch (err) {
    console.error(err);
    return NextResponse.json({ result: heuristicGrade(keyPoints, answer, hint), mode: "demo" });
  }
}
