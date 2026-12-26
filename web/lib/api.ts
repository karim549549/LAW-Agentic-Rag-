import "server-only";
import type { Article } from "./law";

/** Where this server reaches FastAPI, and where the reader's browser does. They differ inside Docker. */
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";
export const PUBLIC_API_URL = process.env.PUBLIC_API_URL ?? API_URL;

async function get<T>(path: string): Promise<T | null> {
  const response = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  if (response.status === 404 || response.status === 422) return null;
  if (!response.ok) throw new Error(`API returned ${response.status} for ${path}`);
  return response.json();
}

export const getArticles = async () => (await get<Article[]>("/articles")) ?? [];
export const getArticle = (series: string, number: string) =>
  get<Article>(`/articles/${encodeURIComponent(series)}/${encodeURIComponent(number)}`);
export const searchArticles = async (query: string) =>
  (await get<Article[]>(`/search?q=${encodeURIComponent(query)}`)) ?? [];
