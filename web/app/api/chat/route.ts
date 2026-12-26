import { API_URL } from "@/lib/api";

/** Pass the question to FastAPI and stream the answer back. Closing the page cancels both. */
export async function POST(request: Request) {
  // Another site must not be able to make a visitor's browser use the model. Browsers let any site
  // send a plain form or text body, but JSON needs a permission this route never gives.
  if (!/^application\/json\b/i.test(request.headers.get("Content-Type") ?? "")) {
    return Response.json({ detail: "send JSON" }, { status: 415 });
  }
  if (!["same-origin", null].includes(request.headers.get("Sec-Fetch-Site"))) {
    return Response.json({ detail: "cross-site request" }, { status: 403 });
  }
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
