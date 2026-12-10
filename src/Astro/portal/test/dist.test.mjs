// ビルドのあと（pnpm build）に実行する。dist/ の出力を確かめる。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

const dist = new URL('../dist/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dist), 'utf8');

test('index.html は lang="ja" を持つ', () => {
  assert.match(read('index.html'), /<html[^>]*\blang="ja"/);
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
