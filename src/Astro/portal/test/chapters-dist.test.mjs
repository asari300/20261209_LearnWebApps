// 章の画面と検索（1.5）の試験。ビルドのあと（pnpm build）に実行し、dist/ を読む。内部リンクの切れは glossary-pages.test.mjs が全 HTML を見る。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { globSync, readFileSync, readdirSync } from 'node:fs';
import { basename } from 'node:path';
import { mergeHits } from '../src/search/render.ts';

const dist = new URL('../dist/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dist), 'utf8');
const slugs = globSync('*/*.md', { cwd: new URL('../../../../content/chapters/', import.meta.url) }).map((f) => basename(f, '.md'));
const terms = JSON.parse(read('glossary/seed.json')).terms;

test('全節の画面があり、h1 が 1 つで、章の一覧とトップのマスから辿れる', () => {
  assert.ok(slugs.length > 0);
  const pages = readdirSync(new URL('chapters/', dist), { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name);
  assert.deepEqual(pages.sort(), [...slugs].sort());
  const list = read('chapters/index.html');
  for (const slug of slugs) {
    assert.equal(read(`chapters/${slug}/index.html`).match(/<h1\b/g)?.length, 1, slug);
    assert.ok(list.includes(`href="/chapters/${slug}/"`), slug);
  }
  const top = read('index.html');
  for (const n of new Set(slugs.map((s) => s.split('-')[0]))) assert.ok(top.includes(`href="/chapters/#chapter-${n}"`), `第 ${n} 章`);
});

test('検索の索引は、用語と章の節の全件（ほかのページは入らない）', async () => {
  const entry = JSON.parse(read('pagefind/pagefind-entry.json'));
  assert.equal(entry.languages.ja.page_count, terms.length + slugs.length);
});

test('名前の一覧は全語で、日本語名・英語名・読み・別名のどれで引いても、その語が結果に入る', () => {
  const names = JSON.parse(read('search/names.json'));
  assert.deepEqual(names, terms.map(({ slug, ja, en, yomi, aliases }) => ({ slug, ja, en, yomi, aliases })));
  const missed = terms.flatMap((t) => [t.ja, t.en, t.yomi, ...t.aliases]
    .filter((q) => !mergeHits(names, q, []).some((h) => h.url === `/glossary/${t.slug}/`)));
  assert.deepEqual(missed, []);
  for (const [q, slug] of [['セマンティックバージョニング', 'semantic-versioning'], ['クロスサイトスクリプティング', 'xss']]) {
    assert.equal(mergeHits(names, q, [])[0]?.url, `/glossary/${slug}/`, q);
  }
});

// pagefind.js はブラウザ用なので、要る分だけの代わりを置いて Node で引く
test('索引を引くと、用語と章の節に当たる', async () => {
  globalThis.document = { currentScript: null, querySelector: () => ({ getAttribute: () => 'ja' }) }; // lang="ja" の索引を選ばせる
  globalThis.window = globalThis;
  globalThis.location = { origin: 'http://localhost' };
  globalThis.fetch = async (u) => new Response(readFileSync(new URL(`.${new URL(u, location.origin).pathname}`, dist)));
  const pagefind = await import(new URL('pagefind/pagefind.js', dist).href);
  await pagefind.options({ basePath: '/pagefind/' }); // 省くと、import した file: の場所が基準になる
  const find = async (q) => Promise.all((await pagefind.search(q)).results.slice(0, 10).map((r) => r.data()));
  for (const [q, url] of [
    ['TLS', '/glossary/tls/'], // 日本語名・英語名
    ['オリジン間リソース共有', '/glossary/cors/'], // 別名
    ['ソケット', '/chapters/4-1-socket-http1/'], // 節の題
    ['骨組み', '/chapters/1-1-skeleton/'],
  ]) assert.ok((await find(q)).some((d) => d.url === url), q);
  const [cors] = (await find('CORS')).filter((d) => d.url === '/glossary/cors/');
  assert.equal(cors.meta.title, 'CORS');
  assert.equal(cors.meta.definition, terms.find((t) => t.slug === 'cors').definition);
  assert.deepEqual(await find('<img src=x onerror=alert(1)>'), []);
});

test('検索の画面: JS なしでも用語集と章の一覧へ辿れ、自前のスクリプトは innerHTML を使わない', () => {
  const html = read('search/index.html');
  for (const href of ['/glossary/', '/chapters/']) assert.ok(html.includes(`href="${href}"`), href);
  assert.match(html, /<noscript>/);
  assert.match(html, /<script\b/);
  // 島の実行時（Svelte・React）は innerHTML を含むので、検索の画面が読むものだけを見る。小さいので HTML に埋め込まれることもある
  const js = [...html.matchAll(/<script\b[^>]*\bsrc="\/([^"]+)"/g)].map((m) => read(m[1]));
  const code = [html, ...js];
  assert.ok(code.some((c) => c.includes('/pagefind/pagefind.js')), '検索のスクリプトが見つからない');
  for (const c of code) assert.doesNotMatch(c, /innerHTML|insertAdjacentHTML/);
});
