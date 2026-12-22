// 章の画面と検索の純粋な部分の単体試験。dist/ は要らない。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chapterHref, rewriteLinks, sortSections } from '../src/chapters/pages.ts';
import { mergeHits, renderResults } from '../src/search/render.ts';

test('章の URL はファイル名の部分。並びは章、節の順（数として）', () => {
  assert.equal(chapterHref('01-astro-portal/1-1-skeleton'), '/chapters/1-1-skeleton/');
  const s = (chapter, section) => ({ data: { chapter, section } });
  assert.deepEqual(sortSections([s(10, 1), s(2, 10), s(2, 2)]), [s(2, 2), s(2, 10), s(10, 1)]);
});

test('相対リンク: ページがあるものは URL に、無いものはパスを添えた文字にする。ほかはそのまま', () => {
  const file = 'content/chapters/01-a/1-1-a.md';
  const pages = new Map([['content/chapters/02-b/2-1-b.md', '/chapters/2-1-b/'], ['content/glossary/tls.md', '/glossary/tls/'], ['content/glossary/', '/glossary/']]);
  const run = (html) => rewriteLinks(html, file, pages);
  assert.equal(run('<a href="../02-b/2-1-b.md#x">次</a>'), '<a href="/chapters/2-1-b/#x">次</a>');
  assert.equal(run('<a href="../../glossary/tls.md" title="t">TLS</a>'), '<a href="/glossary/tls/" title="t">TLS</a>');
  assert.equal(run('<a href="../../glossary/">一覧</a>'), '<a href="/glossary/">一覧</a>');
  assert.equal(run('<a href="../../../src/x/%5Bslug%5D.astro"><code>s.astro</code></a>'), '<code>s.astro</code>（<code>src/x/[slug].astro</code>）');
  assert.equal(run('<a href="../../../src/x/">src/x/</a>'), 'src/x/'); // 文字がパスそのものなら繰り返さない
  assert.equal(run('<a href="a&#x26;b.md">x</a>').includes('<a'), false);
  for (const keep of ['<a href="https://example.com/a.md">o</a>', '<a href="#y">y</a>', '<a href="/glossary/">g</a>', '<code>&lt;a href="x.md"></code>']) assert.equal(run(keep), keep);
});

// innerHTML を使うと落ちる、最小の DOM の代わり
const el = (tag) => ({
  tag, children: [],
  set innerHTML(_) { throw new Error('innerHTML を使った'); },
  append(...c) { this.children.push(...c); },
  replaceChildren(...c) { this.children = c; },
});

test('検索結果: 検索語と meta は textContent と href にだけ入る（タグにならない）', () => {
  const evil = '<img src=x onerror=alert(1)>';
  const status = el('p'), list = el('ol');
  renderResults({ createElement: el }, status, list, evil, [{ url: '/glossary/a/', meta: { title: evil, definition: evil } }], true);
  assert.equal(status.textContent, `「${evil}」の検索結果: 1 件（本文の一致は上位 20 件まで）`);
  const [a, kind, p] = list.children[0].children;
  assert.deepEqual([a.tag, a.href, a.textContent, kind, p.textContent], ['a', '/glossary/a/', evil, '（用語）', evil]);

  renderResults({ createElement: el }, status, list, evil, [], false);
  assert.match(status.textContent, /に当たるページは無い/);
  assert.equal(list.children.length, 0);
});

test('名前の一致は Pagefind の結果より前。大文字小文字と前後の空白を無視し、完全一致が先で、重複しない', () => {
  const name = (slug, ja, en, aliases = []) => ({ slug, ja, en, yomi: 'よみ-' + slug, aliases });
  const names = [name('tls-1-3', 'TLS 1.3', 'TLS 1.3'), name('tls', 'TLS', 'Transport Layer Security'), name('dns', 'DNS', 'Domain Name System', ['ドメインネームシステム'])];
  const hit = (url) => ({ url, meta: { title: url, definition: 'd' } });
  const got = mergeHits(names, '  tls ', [hit('/chapters/4-4/'), hit('/glossary/tls-1-3/')]);
  assert.deepEqual(got.map((h) => h.url), ['/glossary/tls/', '/glossary/tls-1-3/', '/chapters/4-4/']);
  assert.deepEqual([got[0].meta, got[1].meta.definition], [{ title: 'TLS' }, 'd']);
  assert.deepEqual(mergeHits(names, 'ドメインネーム', []).map((h) => h.url), ['/glossary/dns/']);
  assert.deepEqual(mergeHits(names, 'よみ-dns', []).map((h) => h.url), ['/glossary/dns/']);
  assert.deepEqual(mergeHits(names, 'layer', []), []); // 途中の一致は Pagefind に任せる
  assert.deepEqual(mergeHits(names, ' ', []), []);
});
