import type { APIRoute } from 'astro';
import { loadSeed } from '../../glossary/collection.ts';
import { toJson } from '../../glossary/seed.ts';

// 静的なエンドポイント（dist/glossary/seed.json）。原稿の検査を通らないとビルドが落ちるので、検査済みの語だけが出る。
export const GET: APIRoute = async () =>
  new Response(toJson(await loadSeed()), { headers: { 'Content-Type': 'application/json' } });
