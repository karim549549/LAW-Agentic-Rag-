"use client";

import { useParams } from "next/navigation";
import { isLang, text } from "@/lib/i18n";

export default function ErrorPage() {
  const value = String(useParams().lang);
  const t = text[isLang(value) ? value : "ar"];
  return (
    <main className="reader">
      <div className="notice" role="alert">
        <p>{t.errors.unavailable}</p>
        <button type="button" className="button secondary" onClick={() => window.location.reload()}>{t.retry}</button>
      </div>
    </main>
  );
}
