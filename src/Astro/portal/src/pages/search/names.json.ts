import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';

// 検索の画面が名前の一致に使う、用語の名前だけの一覧（dist/search/names.json）。定義は入れない
export const GET: APIRoute = async () => {
  const names = (await getCollection('glossary')).map(({ id, data: { ja, en, yomi, aliases } }) => ({ slug: id, ja, en, yomi, aliases }));
  return new Response(JSON.stringify(names), { headers: { 'Content-Type': 'application/json' } });
};
