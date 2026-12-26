import { digits, type Lang, text } from "@/lib/i18n";
import { type Article, headings } from "@/lib/law";

export function ArticleSheet({ article, lang, as: Heading = "h1" }: { article: Article; lang: Lang; as?: "h1" | "h2" }) {
  const t = text[lang];
  const path = headings(article);
  return (
    <article className="sheet">
      <div lang="ar" dir="rtl">
        <p className="sheet-path">{path.length ? path.join(" ‹ ") : text.ar.promulgation}</p>
        <Heading className="sheet-number">
          {text.ar.article} <b>({digits(article.number, "ar")})</b>
        </Heading>
        <div className="sheet-text">
          {paragraphs(article.text).map((p, i) => <p key={i}>{p}</p>)}
        </div>
      </div>
      <p className="sheet-source">{t.page} {digits(article.page, lang)}</p>
      {t.arabicOnly && <p className="sheet-source">{t.arabicOnly}</p>}
    </article>
  );
}

/** The stored text keeps the Gazette's line breaks. Join lines until one ends a sentence or list item. */
function paragraphs(source: string): string[] {
  const result: string[] = [];
  let open = false;
  for (const line of source.split("\n")) {
    const startsItem = /^([٠-٩]+ ?-|\([أ-ي]\))/.test(line);
    if (open && !startsItem) result[result.length - 1] += ` ${line}`;
    else result.push(line);
    open = !/[.:]$/.test(line);
  }
  return result;
}
