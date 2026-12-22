// Wiki の画面（2.3）の試験。ビルドのあと（pnpm build）に実行し、dist/glossary/ を読む。
// 本文の Markdown が描かれることの確認は、ビルドを直列に回す build.test.mjs にある（.astro/ を共有するので並べて回さない）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';

const dist = new URL('../dist/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dist), 'utf8');
const seed = JSON.parse(read('glossary/seed.json'));
const slugs = seed.terms.map((t) => t.slug);
const jsonldDoc = JSON.parse(read('glossary/terms.jsonld'));
const htmls = readdirSync(dist, { recursive: true }).filter((f) => f.endsWith('.html'));
const hrefs = (html) => [...html.matchAll(/<a\b[^>]*\bhref="([^"]*)"/g)].map((m) => m[1]);
const ldOf = (html) => JSON.parse(html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1]);

test('語の数は原稿のファイル数と同じ', () => {
  assert.equal(slugs.length, readdirSync(new URL('../../../../content/glossary/', import.meta.url)).filter((f) => f.endsWith('.md') && f !== 'README.md').length);
});

test('索引: 全語のリンクがあり、3 つの見方のどれにも全語が出る', () => {
  const html = read('glossary/index.html');
  for (const id of ['gojuon', 'abc', 'category']) {
    const section = html.split(`<section aria-labelledby="${id}">`)[1].split('</section></section>')[0];
    const linked = new Set(hrefs(section).filter((h) => h.startsWith('/glossary/') && !h.includes('#')));
    assert.deepEqual([...linked].sort(), slugs.map((s) => `/glossary/${s}/`).sort(), `${id} の節`);
  }
});

test('索引: 見出しの順が正しく、ページ内リンクの飛び先がある', () => {
  const html = read('glossary/index.html');
  assert.equal([...html.matchAll(/<h1\b/g)].length, 1);
  const ids = new Set([...html.matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]));
  for (const h of hrefs(html).filter((h) => h.startsWith('#'))) assert.ok(ids.has(h.slice(1)), `飛び先が無い: ${h}`);
  assert.equal(hrefs(html).filter((h) => h.startsWith('#category-')).length, 11);
});

test('詳細ページが語の数だけあり、それぞれに DefinedTerm の JSON-LD がある（terms.jsonld と同じ内容）', () => {
  const pages = readdirSync(new URL('glossary/', dist), { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name).sort();
  assert.deepEqual(pages, [...slugs].sort());
  for (const slug of slugs) {
    const ld = ldOf(read(`glossary/${slug}/index.html`));
    assert.ok([].concat(ld['@type']).includes('DefinedTerm'), slug);
    const node = jsonldDoc['@graph'].find((n) => n.termCode === slug);
    assert.deepEqual(ld, { '@context': jsonldDoc['@context'], ...node }, slug);
  }
});

test('詳細ページ: 見出しが 1 つの h1 から飛ばずに降り、言語と本文の入口がある', () => {
  for (const slug of slugs) {
    const html = read(`glossary/${slug}/index.html`);
    const levels = [...html.matchAll(/<h([1-6])\b/g)].map((m) => Number(m[1]));
    assert.equal(levels.filter((l) => l === 1).length, 1, slug);
    levels.reduce((prev, l) => { assert.ok(l <= prev + 1, `${slug}: h${prev} の次が h${l}`); return l; }, 1);
    assert.match(html, /<html[^>]*\blang="ja"/);
    assert.match(html, /<main id="main">/);
  }
});

test('逆向きの関係が出る（http のページに、https が下位として出る）', () => {
  const html = read('glossary/http/index.html');
  assert.match(html, /<ul data-rel="narrower"[^>]*>[\s\S]*?<a href="\/glossary\/https\/"[\s\S]*?<\/ul>/);
  assert.match(html, /<ul data-rel="implemented_by"[^>]*>[\s\S]*?<a href="\/glossary\/nginx\/"/);
  assert.doesNotMatch(html, /<ul data-rel="alternative"/); // 空の種類は出さない
});

test('近傍の図は <title> と <desc> を持つ（関係のある語だけ）', () => {
  const html = read('glossary/http/index.html');
  assert.match(html, /<svg [^>]*role="img"[^>]*aria-labelledby="nb-title nb-desc"/);
  assert.match(html, /<desc id="nb-desc">[^<]*下位: [^<]*HTTPS/);
});

test('内部リンクの切れが 0 件（ページ内リンクの飛び先も）', () => {
  const idsOf = new Map();
  const missing = [];
  for (const f of htmls) {
    for (const h of hrefs(read(f))) {
      const local = h.startsWith('#') ? `/${f}${h}` : h; // 同じページの中のリンクも飛び先を見る
      if (!local.startsWith('/') || local.startsWith('//')) {
        if (!/^(https?:|mailto:)/.test(h)) missing.push(`${f}: 相対リンク ${h}`);
        continue;
      }
      const [path, hash] = local.split('#');
      const file = path.endsWith('/') ? `${path.slice(1)}index.html` : path.slice(1);
      if (!existsSync(new URL(file, dist))) { missing.push(`${f}: ${h}`); continue; }
      if (hash && file.endsWith('.html')) {
        if (!idsOf.has(file)) idsOf.set(file, new Set([...read(file).matchAll(/\bid="([^"]+)"/g)].map((m) => m[1])));
        if (!idsOf.get(file).has(decodeURIComponent(hash))) missing.push(`${f}: 飛び先が無い ${h}`);
      }
    }
  }
  assert.deepEqual(missing, []);
});

test('島のあるページと検索の画面のほか（用語集・章など）は、スクリプトを読み込まない。JSON-LD 以外の script が無い', () => {
  const scripted = ['index.html', 'lab/directives/index.html', 'search/index.html'];
  for (const f of htmls.filter((f) => !scripted.includes(f))) assert.doesNotMatch(read(f).replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, ''), /<script\b/, f);
});
