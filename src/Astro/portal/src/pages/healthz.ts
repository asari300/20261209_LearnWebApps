import type { APIRoute } from 'astro';

// 静的なエンドポイント。ビルド時に dist/healthz として書き出される。
export const GET: APIRoute = () =>
  new Response(JSON.stringify({ status: 'ok', framework: 'astro' }), {
    headers: { 'Content-Type': 'application/json' },
  });
