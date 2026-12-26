export type Article = {
  id: string;
  series: "law" | "promulgation";
  number: number;
  book: string | null;
  part: string | null;
  chapter: string | null;
  branch: string | null;
  text: string;
  page: number;
};

export type Section = { title: string; book: string; first: number; last: number };

export const articlePath = (lang: string, a: Pick<Article, "series" | "number">) => `/${lang}/law/${a.series}/${a.number}`;

export const headings = (a: Article) => [a.book, a.part, a.chapter, a.branch].filter((h): h is string => Boolean(h));

/** Consecutive articles that share a book, part and chapter. */
export function sections(articles: Article[]): Section[] {
  const result: (Section & { key: string })[] = [];
  for (const a of articles) {
    if (a.series !== "law") continue;
    const key = [a.book, a.part, a.chapter].join("|");
    const last = result.at(-1);
    if (last?.key === key) last.last = a.number;
    else result.push({ key, title: a.chapter ?? a.part ?? a.book ?? "", book: a.book ?? "", first: a.number, last: a.number });
  }
  return result.map(({ title, book, first, last }) => ({ title, book, first, last }));
}
