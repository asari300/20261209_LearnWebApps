// ビルドのあと（pnpm build）に実行する。dist/ の出力を確かめる。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, globSync, readFileSync, readdirSync } from 'node:fs';
import jsonld from 'jsonld';

const dist = new URL('../dist/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dist), 'utf8');

test('index.html は lang="ja" を持つ', () => {
  assert.match(read('index.html'), /<html[^>]*\blang="ja"/);
});

test('トップの件数は、3 つのコレクションの元のファイルの数と一致する', () => {
  const count = (pattern, dir) => globSync(pattern, { cwd: new URL(dir, import.meta.url) }).filter((f) => !f.endsWith('README.md')).length;
  for (const [name, n] of [
    ['glossary', count('*.md', '../../../../content/glossary/')],
    ['chapters', count('*/*.md', '../../../../content/chapters/')],
    ['showcase', count('*/*/app.toml', '../../../')],
  ]) {
    assert.ok(n > 0);
    assert.match(read('index.html'), new RegExp(`data-count="${name}">${n}<`));
  }
});

test('ギャラリーは全実装のカードと、章からのリンクを持ち、サムネイルがあれば画像を出す', () => {
  const html = read('index.html');
  const src = new URL('../../../', import.meta.url);
  const ids = globSync('*/*/app.toml', { cwd: src }).map((f) => f.split('/').at(-2));
  assert.equal(html.match(/<li id="app-/g).length, ids.length);
  for (const id of ids) {
    const card = html.match(new RegExp(`<li id="app-${id}"[\\s\\S]*?</article>`))?.[0];
    assert.ok(card, `${id} のカードが無い`);
    assert.ok(html.includes(`href="#app-${id}"`), `${id} へのリンクが無い`);
    if (!existsSync(new URL(`../src/assets/thumbs/${id}.png`, import.meta.url))) assert.match(card, /画像はまだ無い/);
    else {
      const img = card.match(/<img[^>]*\ssrc="\/([^"]+)"/)?.[1];
      assert.ok(img && existsSync(new URL(img, dist)), `${id} の画像が無い`);
      assert.match(card, /<img[^>]*\salt="[^"]+"/);
    }
  }
  assert.equal(html.match(/<li class="stamp /g).length, 27);
});

test('healthz は {"status":"ok"} を含む JSON', () => {
  assert.equal(JSON.parse(read('healthz')).status, 'ok');
});

test('HTML に外部の CDN への参照が無い', () => {
  const htmls = readdirSync(dist, { recursive: true }).filter((f) => f.endsWith('.html'));
  assert.ok(htmls.length > 0);
  for (const f of htmls) {
    assert.doesNotMatch(read(f), /<(?:script|link|img|iframe)\b[^>]*\b(?:src|href)="(?:https?:)?\/\//, `${f} に外部参照`);
  }
});

// 用語集の機械可読な出力（2.4）。spec/wiki/seed.json は、今の原稿からの出力（dist/ の seed.json）の写し
test('spec/wiki/seed.json は今の原稿からの出力と一致する（直したら pnpm glossary:seed）', () => {
  const copy = readFileSync(new URL('../../../../spec/wiki/seed.json', import.meta.url), 'utf8');
  assert.equal(copy, read('glossary/seed.json'), 'spec/wiki/seed.json が古い。pnpm glossary:seed で作り直す');
  assert.equal(JSON.parse(copy).terms.length, readdirSync(new URL('../../../../content/glossary/', import.meta.url)).filter((f) => f.endsWith('.md') && f !== 'README.md').length);
});

test('terms.jsonld は網なしで展開でき、語の数だけ DefinedTerm がある', async () => {
  const doc = JSON.parse(read('glossary/terms.jsonld'));
  const lines = (await jsonld.toRDF(doc, { format: 'application/n-quads', documentLoader: async (u) => { throw new Error(`網に出ようとした: ${u}`); } })).trim().split('\n');
  assert.ok(lines.length > 0);
  const terms = JSON.parse(read('glossary/seed.json')).terms.length;
  assert.equal(lines.filter((l) => l.endsWith('<https://schema.org/DefinedTerm> .')).length, terms);
  assert.equal(doc['@graph'][0]['@id'], 'http://localhost:4321/glossary/');
});
