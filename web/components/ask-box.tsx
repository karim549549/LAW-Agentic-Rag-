"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { articleNumber, type Lang, text } from "@/lib/i18n";

type Props = {
  lang: Lang;
  placeholder: string;
  autoFocus?: boolean;
  busy?: boolean;
  onStop?: () => void;
  /** Without this, the question opens on the answer page. */
  onAsk?: (question: string) => void;
};

export function AskBox({ lang, placeholder, autoFocus, busy, onStop, onAsk }: Props) {
  const t = text[lang];
  const router = useRouter();
  const [value, setValue] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);

  function submit() {
    const question = value.trim();
    if (!question || busy) return;
    const article = articleNumber(question);
    if (article) return router.push(`/${lang}/law/law/${article}`);
    if (!onAsk) return router.push(`/${lang}/ask?q=${encodeURIComponent(question)}`);
    setValue("");
    onAsk(question);
  }

  return (
    <form className="ask-box" onSubmit={(e) => { e.preventDefault(); submit(); }} onClick={() => field.current?.focus()}>
      <textarea
        ref={field}
        rows={1}
        dir="auto"
        maxLength={2000}
        value={value}
        autoFocus={autoFocus}
        placeholder={placeholder}
        aria-label={placeholder}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); }
        }}
      />
      {busy
        ? <button type="button" className="button" onClick={onStop}>{t.stop}</button>
        : <button type="submit" className="button" disabled={!value.trim()}>{t.ask}</button>}
    </form>
  );
}
