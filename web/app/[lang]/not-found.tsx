"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { isLang, text } from "@/lib/i18n";

export default function NotFound() {
  const value = String(useParams().lang);
  const lang = isLang(value) ? value : "ar";
  return (
    <main className="reader">
      <h1>{text[lang].notFound}</h1>
      <p><Link href={`/${lang}`}>{text[lang].home}</Link></p>
    </main>
  );
}
