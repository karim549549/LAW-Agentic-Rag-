"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import type { Lang } from "@/lib/i18n";

type Props = { lang: Lang; label: string };

function WithQuery({ lang, label }: Props) {
  const other = lang === "ar" ? "en" : "ar";
  const query = useSearchParams().toString();
  const path = usePathname().replace(/^\/(ar|en)/, `/${other}`);
  // A full page load, because the document's language and direction change.
  return <a href={query ? `${path}?${query}` : path} lang={other}>{label}</a>;
}

export function LanguageLink(props: Props) {
  return <Suspense fallback={<span>{props.label}</span>}><WithQuery {...props} /></Suspense>;
}
