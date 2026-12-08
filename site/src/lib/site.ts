/** Brand + article helpers shared by every page. */
import brand from "@design/brand.json";
import { getCollection } from "astro:content";

export { brand };

export async function publishedArticles() {
  const all = await getCollection("articles", ({ data }) => import.meta.env.DEV || !data.draft);
  return all.sort((a, b) => b.data.published.valueOf() - a.data.published.valueOf());
}

export const formatDate = (d: Date) =>
  d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
