import { NextResponse } from "next/server";
import { hasApiKey, structuredCall, TutorRefusal } from "@/lib/claude";
import { DEMO_TOPICS, findDemoLesson } from "@/lib/demo";
import { normalizeLesson } from "@/lib/normalize";
import { explainUserPrompt, TUTOR_SYSTEM_PROMPT } from "@/lib/prompt";
import { lessonSchema } from "@/lib/schema";
import type { ExplainResponse, Lesson, Level } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 120;

const LEVELS: Level[] = ["beginner", "intermediate", "expert"];

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const topic = String(body.topic ?? "").trim().slice(0, 200);
  const level: Level = LEVELS.includes(body.level) ? body.level : "intermediate";

  if (!topic) {
    return NextResponse.json({ error: "Please enter a topic." }, { status: 400 });
  }

  if (!hasApiKey()) {
    const lesson = findDemoLesson(topic, level);
    if (lesson) return NextResponse.json<ExplainResponse>({ lesson, mode: "demo" });
    return NextResponse.json(
      {
        error: `Demo mode: no API key configured, so only these topics are available: ${DEMO_TOPICS.join(", ")}.`,
        demoTopics: DEMO_TOPICS,
      },
      { status: 503 },
    );
  }

  try {
    const raw = await structuredCall<Omit<Lesson, "level">>({
      system: TUTOR_SYSTEM_PROMPT,
      user: explainUserPrompt(topic, level),
      schema: lessonSchema,
      effort: "low",
    });
    return NextResponse.json<ExplainResponse>({ lesson: normalizeLesson({ ...raw, level }), mode: "live" });
  } catch (err) {
    console.error(err);
    const fallback = findDemoLesson(topic, level);
    if (fallback) {
      return NextResponse.json<ExplainResponse>({ lesson: fallback, mode: "demo", notice: "Live AI was unavailable, showing a prepared lesson." });
    }
    const message =
      err instanceof TutorRefusal ? "The tutor can't help with this topic. Try another one." : "The AI tutor is unavailable right now. Please try again.";
    return NextResponse.json({ error: message }, { status: 502 });
  }
}
