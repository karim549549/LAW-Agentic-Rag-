import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Conversation } from "@/components/conversation";
import { getArticles, PUBLIC_API_URL } from "@/lib/api";
import { type Lang } from "@/lib/i18n";
import { sections } from "@/lib/law";

type Props = { params: Promise<{ lang: Lang }>; searchParams: Promise<{ q?: string | string[] }> };

const question = async (props: Props) => String((await props.searchParams).q ?? "").trim().slice(0, 2000);

export async function generateMetadata(props: Props): Promise<Metadata> {
  return { title: (await question(props)).slice(0, 80), robots: { index: false } };
}

export default async function Ask(props: Props) {
  const { lang } = await props.params;
  const q = await question(props);
  if (!q) redirect(`/${lang}`);
  const articles = await getArticles().catch(() => []);
  return <Conversation key={q} lang={lang} first={q} sections={sections(articles)} apiUrl={PUBLIC_API_URL} />;
}
