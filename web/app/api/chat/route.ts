import { API_URL } from "@/lib/api";

/** Pass the question to FastAPI and stream the answer back. Closing the page cancels both. */
export async function POST(request: Request) {
  try {
    const upstream = await fetch(`${API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: await request.text(),
      signal: request.signal,
    });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("Content-Type") ?? "application/json",
        "Cache-Control": "no-cache, no-transform",
      },
    });
  } catch {
    return Response.json({ detail: "unavailable" }, { status: 503 });
  }
}
