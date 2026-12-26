import Link from "next/link";
import { AskBox } from "@/components/ask-box";
import { LawMap } from "@/components/law-map";
import { getArticles } from "@/lib/api";
import { type Lang, text } from "@/lib/i18n";
import { sections } from "@/lib/law";

export const dynamic = "force-dynamic";

export default async function Start({ params }: { params: Promise<{ lang: Lang }> }) {
  const { lang } = await params;
  const t = text[lang];
  const articles = await getArticles().catch(() => []); // the page still works without the map
  return (
    <main className="start">
      <p className="tagline">{t.tagline}</p>
      <h1>{t.heading}</h1>
      <AskBox lang={lang} placeholder={t.placeholder} autoFocus />
      <ul className="examples" aria-label={t.examplesLabel}>
        {t.examples.map((q) => (
          <li key={q}><Link prefetch={false} href={`/${lang}/ask?q=${encodeURIComponent(q)}`}>{q}</Link></li>
        ))}
      </ul>
      {articles.length > 0 && <LawMap lang={lang} sections={sections(articles)} />}
      <p className="disclaimer">{t.disclaimer}</p>
    </main>
  );
}
