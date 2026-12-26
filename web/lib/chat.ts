import type { Article } from "./law";
import type { Text } from "./i18n";

export type Claim = { text: string; articles: string[] };
export type Step = { step: keyof Text["steps"]; detail?: string; articles?: string[] };
export type Outcome =
  | { type: "answer"; claims: Claim[]; articles: Article[] }
  | { type: "question" | "not_covered"; text: string }
  | { type: "unsupported" | "stopped" }
  | { type: "error"; code: keyof Text["errors"] };
export type Turn = { question: string; steps: Step[]; outcome?: Outcome };
type ServerEvent = Outcome | ({ type: "status" } & Step);

/** What the model sees of the earlier turns. Turns that failed are left out. */
export function toMessages(turns: Turn[], question: string) {
  const messages = turns.flatMap(({ question, outcome }) => {
    let content = "";
    if (outcome?.type === "answer") {
      content = outcome.claims.map((c) => `${c.text} (${c.articles.map((a) => a.split(":")[1]).join(", ")})`).join("\n");
    } else if (outcome?.type === "question" || outcome?.type === "not_covered") content = outcome.text;
    return content.trim()
      ? [{ role: "user", content: question }, { role: "assistant", content: content.slice(0, 2000) }]
      : [];
  });
  return [...messages.slice(-10), { role: "user", content: question }];
}

export async function* streamAnswer(
  apiUrl: string, turns: Turn[], question: string, signal: AbortSignal,
): AsyncGenerator<ServerEvent> {
  const response = await fetch(`${apiUrl}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages: toMessages(turns, question) }),
    signal,
  });
  if (!response.ok || !response.body) {
    yield { type: "error", code: response.status === 422 ? "invalid" : "unavailable" };
    return;
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";
    for (const block of blocks) {
      const [event, data] = block.split("\n");
      yield { type: event.slice(7), ...JSON.parse(data.slice(6)) } as ServerEvent;
    }
  }
}
