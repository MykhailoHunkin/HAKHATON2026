import { NextResponse } from "next/server";
import { hasApiKey, structuredCall } from "@/lib/claude";
import { demoReexplain } from "@/lib/demo";
import { REEXPLAIN_SYSTEM_PROMPT, reexplainUserPrompt } from "@/lib/prompt";
import { reexplainSchema } from "@/lib/schema";
import type { Level, ReexplainResult } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const topic = String(body.topic ?? "").slice(0, 200);
  const level = (body.level ?? "intermediate") as Level;
  const stepIndex = Number(body.stepIndex ?? 0);
  const attempt = Math.max(1, Math.min(3, Number(body.attempt ?? 1)));
  const step = body.step ?? {};

  const fallback = () =>
    demoReexplain(topic, level, stepIndex, attempt) ?? {
      title: String(step.title ?? ""),
      explanation: `Let's slow down: ${String(step.explanation ?? "")}`,
      example: String(step.example ?? ""),
    };

  if (!hasApiKey()) return NextResponse.json<ReexplainResult>(fallback());
  try {
    const r = await structuredCall<ReexplainResult>({
      system: REEXPLAIN_SYSTEM_PROMPT,
      user: reexplainUserPrompt(topic, level, { title: String(step.title), explanation: String(step.explanation), example: String(step.example) }, attempt),
      schema: reexplainSchema,
      effort: "low",
      maxTokens: 3000,
    });
    return NextResponse.json<ReexplainResult>(r);
  } catch (err) {
    console.error(err);
    return NextResponse.json<ReexplainResult>(fallback());
  }
}
