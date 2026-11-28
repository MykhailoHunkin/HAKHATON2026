import { NextResponse } from "next/server";
import { hasApiKey, structuredCall } from "@/lib/claude";
import { DEMO_PHOTO } from "@/lib/demo";
import { PHOTO_SYSTEM_PROMPT } from "@/lib/prompt";
import { photoSchema } from "@/lib/schema";
import type { PhotoHelp } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 120;

const TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"] as const;

export async function POST(req: Request) {
  const body = await req.json().catch(() => ({}));
  const data = String(body.data ?? "");
  const mediaType = String(body.mediaType ?? "");
  const note = String(body.note ?? "").slice(0, 300);

  if (!hasApiKey()) {
    return NextResponse.json({ help: DEMO_PHOTO, mode: "demo" });
  }
  if (!data || !TYPES.includes(mediaType as (typeof TYPES)[number]) || data.length > 7_000_000) {
    return NextResponse.json({ error: "Please upload a JPG, PNG or WebP image under 5 MB." }, { status: 400 });
  }
  try {
    const help = await structuredCall<PhotoHelp>({
      system: PHOTO_SYSTEM_PROMPT,
      user: [
        { type: "image", source: { type: "base64", media_type: mediaType as (typeof TYPES)[number], data } },
        { type: "text", text: note ? `Student's note: ${note}` : "Help me with this problem." },
      ],
      schema: photoSchema,
      effort: "low",
      maxTokens: 6000,
    });
    help.hints = help.hints.slice(0, 3);
    return NextResponse.json({ help, mode: "live" });
  } catch (err) {
    console.error(err);
    return NextResponse.json({ error: "Couldn't read the photo. Try a clearer picture." }, { status: 502 });
  }
}
