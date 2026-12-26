import type { Metadata } from "next";
import { Amiri, IBM_Plex_Sans, IBM_Plex_Sans_Arabic, Newsreader } from "next/font/google";
import Link from "next/link";
import { notFound } from "next/navigation";
import { LanguageLink } from "@/components/language-link";
import { isLang, LANGS, text } from "@/lib/i18n";
import "../globals.css";

// The generated Latin fallback faces contain Arabic letters and would win over our Arabic fonts, so they are off.
const amiri = Amiri({ subsets: ["arabic"], weight: ["400", "700"], variable: "--amiri" });
const newsreader = Newsreader({ subsets: ["latin"], adjustFontFallback: false, variable: "--newsreader" });
const plex = IBM_Plex_Sans({ subsets: ["latin"], adjustFontFallback: false, weight: ["400", "500", "600"], variable: "--plex" });
const plexArabic = IBM_Plex_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600"], variable: "--plex-arabic" });
const fonts = [amiri, newsreader, plex, plexArabic].map((f) => f.variable).join(" ");

export const dynamicParams = false;
export const generateStaticParams = () => LANGS.map((lang) => ({ lang }));

export async function generateMetadata({ params }: { params: Promise<{ lang: string }> }): Promise<Metadata> {
  const { lang } = await params;
  if (!isLang(lang)) return {};
  return { title: { default: text[lang].title, template: `%s | ${text[lang].name}` }, description: text[lang].tagline };
}

export default async function Layout({ children, params }: { children: React.ReactNode; params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!isLang(lang)) notFound();
  const t = text[lang];
  return (
    <html lang={lang} dir={lang === "ar" ? "rtl" : "ltr"} className={fonts}>
      <body>
        <header className="site-header">
          <Link href={`/${lang}`} className="wordmark">{t.name}</Link>
          <nav>
            <Link href={`/${lang}/law`}>{t.browse}</Link>
            <LanguageLink lang={lang} label={t.otherLang} />
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
