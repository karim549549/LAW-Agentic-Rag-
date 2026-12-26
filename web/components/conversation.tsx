"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { type Outcome, streamAnswer, type Turn } from "@/lib/chat";
import { digits, type Lang, text } from "@/lib/i18n";
import { type Article, articlePath, type Section } from "@/lib/law";
import { ArticleSheet } from "./article-sheet";
import { AskBox } from "./ask-box";
import { LawMap } from "./law-map";

type Props = { lang: Lang; first: string; sections: Section[]; apiUrl: string };

export function Conversation({ lang, first, sections, apiUrl }: Props) {
  const t = text[lang];
  const [turns, setTurns] = useState<Turn[]>([]);
  const [open, setOpen] = useState<Article | null>(null);
  const running = useRef<AbortController | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const storageKey = `conversation:${first}`;
  const busy = turns.length > 0 && !turns[turns.length - 1].outcome;

  const ask = useCallback(async (before: Turn[], question: string) => {
    const controller = new AbortController();
    running.current?.abort();
    running.current = controller;
    const turn: Turn = { question, steps: [{ step: "start" }] };
    const show = (outcome?: Outcome) => {
      if (running.current !== controller) return;
      if (outcome) turn.outcome = outcome;
      const next = [...before, { ...turn, steps: [...turn.steps] }];
      setTurns(next);
      if (outcome) save(storageKey, next);
    };
    show();
    try {
      for await (const event of streamAnswer(apiUrl, before, question, controller.signal)) {
        if (event.type !== "status") {
          if (event.type === "answer" && window.matchMedia("(min-width: 61rem)").matches) setOpen(event.articles[0]);
          return show(event);
        }
        turn.steps.push(event);
        show();
      }
      show({ type: "error", code: "failed" });
    } catch {
      show(controller.signal.aborted ? { type: "stopped" } : { type: "error", code: "unavailable" });
    }
  }, [apiUrl, storageKey]);

  useEffect(() => {
    // Wait a tick so that React's development double mount sends one question, not two.
    const timer = setTimeout(() => {
      const saved = load(storageKey);
      if (saved.length) setTurns(saved);
      else void ask([], first);
    });
    return () => {
      clearTimeout(timer);
      const controller = running.current;
      running.current = null;
      controller?.abort();
    };
  }, [ask, first, storageKey]);

  const close = useCallback(() => {
    setOpen(null);
    opener.current?.focus();
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  const show = (article: Article, from: HTMLElement) => { opener.current = from; setOpen(article); };

  return (
    <main className={open ? "ask with-sheet" : "ask"}>
      <div className="conversation">
        {turns.map((turn, i) => (
          <section key={i} className="turn" aria-busy={!turn.outcome}>
            {i === 0 ? <h1 dir="auto">{turn.question}</h1> : <h2 dir="auto">{turn.question}</h2>}
            {turn.outcome
              ? <Result lang={lang} outcome={turn.outcome} sections={sections} openId={open?.id} onOpen={show}
                  onRetry={i === turns.length - 1 ? () => ask(turns.slice(0, i), turn.question) : undefined} />
              : <Progress lang={lang} turn={turn} />}
          </section>
        ))}
        <div className="follow-up">
          <AskBox lang={lang} placeholder={t.followUp} busy={busy} onStop={() => running.current?.abort()}
            onAsk={(question) => ask(turns, question)} />
          <p className="disclaimer">{t.disclaimer}</p>
        </div>
      </div>
      {open && (
        <aside className="side" aria-label={`${t.article} ${digits(open.number, lang)}`}>
          <div className="side-bar">
            <Link href={articlePath(lang, open)}>{t.openArticle}</Link>
            <button type="button" className="plain" onClick={close}>{t.close}</button>
          </div>
          <ArticleSheet key={open.id} article={open} lang={lang} as="h2" />
        </aside>
      )}
    </main>
  );
}

function Progress({ lang, turn }: { lang: Lang; turn: Turn }) {
  const t = text[lang];
  const step = turn.steps[turn.steps.length - 1];
  const numbers = step.articles?.map((id) => `(${digits(Number(id.split(":")[1]), lang)})`).join(" ");
  return (
    <p className="progress" role="status">
      <span>{t.steps[step.step] ?? t.steps.start}</span> <bdi>{step.detail ?? numbers}</bdi>
    </p>
  );
}

type ResultProps = {
  lang: Lang;
  outcome: Outcome;
  sections: Section[];
  openId?: string;
  onOpen: (article: Article, from: HTMLElement) => void;
  onRetry?: () => void;
};

function Result({ lang, outcome, sections, openId, onOpen, onRetry }: ResultProps) {
  const t = text[lang];
  if (outcome.type === "question") return <p className="clarify" dir="auto">{outcome.text}</p>;
  if (outcome.type === "not_covered") {
    return <div className="notice"><p><b>{t.notCovered}</b></p>{outcome.text && <p dir="auto">{outcome.text}</p>}</div>;
  }
  if (outcome.type !== "answer") {
    const message = outcome.type === "error" ? t.errors[outcome.code] ?? t.errors.failed : t[outcome.type];
    return (
      <div className="notice" role={outcome.type === "error" ? "alert" : undefined}>
        <p>{message}</p>
        {onRetry && <button type="button" className="button secondary" onClick={onRetry}>{t.retry}</button>}
      </div>
    );
  }

  const byId = new Map(outcome.articles.map((a) => [a.id, a]));
  const cited = outcome.articles.filter((a) => a.series === "law").map((a) => a.number);
  return (
    <>
      <div className="claims">
        {outcome.claims.map((claim, i) => (
          <p key={i} dir="auto">
            {claim.text}{" "}
            {claim.articles.map((id) => {
              const article = byId.get(id);
              return article && (
                <button key={id} type="button" className="cite" aria-pressed={id === openId}
                  aria-label={`${t.openArticle} ${digits(article.number, lang)}`} onClick={(e) => onOpen(article, e.currentTarget)}>
                  ({digits(article.number, lang)})
                </button>
              );
            })}
          </p>
        ))}
      </div>
      <h3>{t.sources}</h3>
      <ul className="sources">
        {outcome.articles.map((a) => (
          <li key={a.id}>
            <button type="button" aria-pressed={a.id === openId} onClick={(e) => onOpen(a, e.currentTarget)}>
              <b>({digits(a.number, lang)})</b>
              <span lang="ar" dir="rtl">{a.chapter ?? a.part ?? a.book ?? text.ar.promulgation}</span>
            </button>
          </li>
        ))}
      </ul>
      {cited.length > 0 && sections.length > 0 && <LawMap lang={lang} sections={sections} cited={cited} />}
    </>
  );
}

function save(key: string, turns: Turn[]) {
  try { sessionStorage.setItem(key, JSON.stringify(turns.filter((t) => t.outcome?.type !== "error"))); } catch { /* storage is optional */ }
}

function load(key: string): Turn[] {
  try { return JSON.parse(sessionStorage.getItem(key) ?? "[]"); } catch { return []; }
}
