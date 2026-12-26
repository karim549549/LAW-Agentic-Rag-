import type { Metadata } from "next";
import Link from "next/link";
import { getArticles, searchArticles } from "@/lib/api";
import { digits, type Lang, text } from "@/lib/i18n";
import { type Article, articlePath, sections } from "@/lib/law";

type Props = { params: Promise<{ lang: Lang }>; searchParams: Promise<{ q?: string | string[] }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: text[(await params).lang].browse };
}

export default async function Browse({ params, searchParams }: Props) {
  const { lang } = await params;
  const t = text[lang];
  const q = String((await searchParams).q ?? "").trim().slice(0, 300);
  const articles = q ? await searchArticles(q) : await getArticles();
  return (
    <main className="browse">
      <h1>{t.tagline}</h1>
      <form className="law-search" role="search">
        <input type="search" name="q" key={q} defaultValue={q} dir="auto" maxLength={300} placeholder={t.searchLaw} aria-label={t.searchLaw} />
        <button className="button">{t.search}</button>
      </form>
      {q ? (
        <section>
          <h2>{t.results} <bdi>{q}</bdi></h2>
          {articles.length ? <List lang={lang} articles={articles} /> : <p>{t.noResults}</p>}
          <p><Link href={`/${lang}/law`}>{t.allArticles}</Link></p>
        </section>
      ) : (
        <Contents lang={lang} articles={articles} />
      )}
    </main>
  );
}

function Contents({ lang, articles }: { lang: Lang; articles: Article[] }) {
  const law = articles.filter((a) => a.series === "law");
  const groups = sections(law);
  return (
    <>
      <section>
        <h2 lang={lang}>{text[lang].promulgation}</h2>
        <List lang={lang} articles={articles.filter((a) => a.series === "promulgation")} />
      </section>
      {groups.map((s, i) => (
        <section key={s.first} id={`a${s.first}`} lang="ar" dir="rtl">
          {groups[i - 1]?.book !== s.book && <h2>{s.book}</h2>}
          <h3>{s.title} <small>({digits(s.first, "ar")}–{digits(s.last, "ar")})</small></h3>
          <List lang={lang} articles={law.slice(s.first - 1, s.last)} />
        </section>
      ))}
    </>
  );
}

function List({ lang, articles }: { lang: Lang; articles: Article[] }) {
  return (
    <ol className="article-list" lang="ar" dir="rtl">
      {articles.map((a) => (
        <li key={a.id}>
          <Link prefetch={false} href={articlePath(lang, a)}>
            <b>({digits(a.number, "ar")})</b>
            <span>{a.text.replaceAll("\n", " ").slice(0, 170)}</span>
          </Link>
        </li>
      ))}
    </ol>
  );
}
