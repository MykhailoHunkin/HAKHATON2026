import { NextResponse } from "next/server";
import { hasApiKey, structuredCall } from "@/lib/claude";
import { demoTeacherSummary } from "@/lib/demo";
import { TEACHER_SUMMARY_SYSTEM_PROMPT } from "@/lib/prompt";
import { teacherSummarySchema } from "@/lib/schema";
import type { TeacherSummary } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const data = body.data ?? {};
  const fallback = () => demoTeacherSummary(data);

  if (!hasApiKey()) return NextResponse.json({ summary: fallback(), mode: "demo" });
  try {
    const summary = await structuredCall<TeacherSummary>({
      system: TEACHER_SUMMARY_SYSTEM_PROMPT,
      user: `Class data (JSON):\n${JSON.stringify(data).slice(0, 12000)}`,
      schema: teacherSummarySchema,
      effort: "low",
      maxTokens: 4000,
    });
    return NextResponse.json({ summary, mode: "live" });
  } catch (err) {
    console.error(err);
    return NextResponse.json({ summary: fallback(), mode: "demo" });
  }
}
