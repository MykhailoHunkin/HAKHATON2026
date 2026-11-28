import { NextResponse } from "next/server";
import { hasApiKey, structuredCall } from "@/lib/claude";
import { heuristicLevel } from "@/lib/demo";
import { LEVEL_SYSTEM_PROMPT, levelUserPrompt } from "@/lib/prompt";
import { levelSchema } from "@/lib/schema";
import type { LevelDecision } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const query = String(body.query ?? "").slice(0, 300);
  const history = body.history && typeof body.history === "object" ? body.history : null;
  const historyText = String(body.historyText ?? "").slice(0, 600);

  if (!hasApiKey()) {
    return NextResponse.json<LevelDecision>(heuristicLevel(query, history));
  }
  try {
    const d = await structuredCall<LevelDecision>({
      system: LEVEL_SYSTEM_PROMPT,
      user: levelUserPrompt(query, historyText),
      schema: levelSchema,
      effort: "low",
      maxTokens: 4000,
    });
    d.confidence = Math.max(0, Math.min(1, d.confidence));
    d.diagnostic = d.diagnostic.slice(0, 2).map((q) => ({ ...q, correctIndex: Math.min(Math.max(0, q.correctIndex), q.options.length - 1) }));
    return NextResponse.json<LevelDecision>(d);
  } catch (err) {
    console.error(err);
    return NextResponse.json<LevelDecision>(heuristicLevel(query, history));
  }
}
