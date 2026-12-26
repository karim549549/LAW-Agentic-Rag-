import Link from "next/link";
import { digits, type Lang, text } from "@/lib/i18n";
import type { Section } from "@/lib/law";

const TOTAL = 298;

/** One bar for the whole law, divided by chapter. Cited articles are marked at their position. */
export function LawMap({ lang, sections, cited = [] }: { lang: Lang; sections: Section[]; cited?: number[] }) {
  const t = text[lang];
  return (
    <figure className="law-map">
      <nav aria-label={t.mapLabel}>
        {sections.map((s, i) => {
          const marks = cited.filter((n) => n >= s.first && n <= s.last);
          const size = s.last - s.first + 1;
          return (
            <Link
              key={s.first}
              href={`/${lang}/law#a${s.first}`}
              style={{ flexGrow: size }}
              className={i > 0 && sections[i - 1].book !== s.book ? "new-book" : undefined}
              aria-label={`${s.title} (${digits(s.first, lang)}–${digits(s.last, lang)})`}
              data-edge={s.first < TOTAL / 4 ? "start" : s.first > (TOTAL * 3) / 4 ? "end" : undefined}
            >
              {marks.map((n) => <i key={n} style={{ insetInlineStart: `${((n - s.first + 0.5) / size) * 100}%` }} />)}
              <span className="map-tip" aria-hidden dir="rtl">{s.title} ({digits(s.first, "ar")}–{digits(s.last, "ar")})</span>
            </Link>
          );
        })}
      </nav>
      <figcaption>{cited.length ? t.mapCited : t.mapHint}</figcaption>
    </figure>
  );
}
