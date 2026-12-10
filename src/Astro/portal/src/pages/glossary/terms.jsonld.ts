import type { APIRoute } from 'astro';
import { loadSeed } from '../../glossary/collection.ts';
import { buildJsonLd } from '../../glossary/jsonld.ts';
import { toJson } from '../../glossary/seed.ts';

// 静的なエンドポイント（dist/glossary/terms.jsonld）。@id の元の site は astro.config.mjs の site。
export const GET: APIRoute = async ({ site }) =>
  new Response(toJson(buildJsonLd(await loadSeed(), site!.href)), { headers: { 'Content-Type': 'application/ld+json' } });
