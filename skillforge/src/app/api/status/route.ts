import { NextResponse } from "next/server";
import { hasApiKey, MODEL } from "@/lib/claude";
import { DEMO_TOPICS } from "@/lib/demo";

export const dynamic = "force-dynamic";

export function GET() {
  const live = hasApiKey();
  return NextResponse.json({ mode: live ? "live" : "demo", model: live ? MODEL : null, demoTopics: DEMO_TOPICS });
}
