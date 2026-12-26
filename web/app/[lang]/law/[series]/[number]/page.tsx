import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { cache } from "react";
import { ArticleSheet } from "@/components/article-sheet";
import { AskBox } from "@/components/ask-box";
import { getArticle } from "@/lib/api";
import { digits, type Lang, text } from "@/lib/i18n";
import { articlePath } from "@/lib/law";

type Props = { params: Promise<{ lang: Lang; series: string; number: string }> };

const load = cache(getArticle);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang, series, number } = await params;
  const article = await load(series, number);
  return article ? { title: `${text[lang].article} ${digits(article.number, lang)}` } : {};
}

export default async function ArticlePage({ params }: Props) {
  const { lang, series, number } = await params;
  const article = await load(series, number);
  if (!article) notFound();
  const t = text[lang];
  const last = article.series === "law" ? 298 : 13;
  return (
    <main className="reader">
      <ArticleSheet article={article} lang={lang} />
      <nav className="pager">
        {article.number > 1 && <Link rel="prev" href={articlePath(lang, { ...article, number: article.number - 1 })}>{t.previous}</Link>}
        {article.number < last && <Link rel="next" href={articlePath(lang, { ...article, number: article.number + 1 })}>{t.next}</Link>}
      </nav>
      <AskBox lang={lang} placeholder={t.placeholder} />
    </main>
  );
}
