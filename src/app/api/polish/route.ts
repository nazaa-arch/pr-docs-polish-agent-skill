import { NextResponse } from "next/server";
import { analyzeDraft } from "@/lib/polish";

export async function POST(request: Request) {
  const body = (await request.json()) as { text?: string; mode?: "pr" | "docs" };
  const result = analyzeDraft(body.text ?? "", body.mode ?? "pr");
  return NextResponse.json(result);
}
