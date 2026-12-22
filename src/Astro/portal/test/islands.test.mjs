// 島（1.4）の試験。絞り込みの純関数と、ビルドのあと（pnpm build）の dist/ の HTML。
// ブラウザでの動き（絞り込み、複写、hydrate の時機）は、ここでは見ない。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { globSync, readFileSync } from 'node:fs';
import { AXES, NO_SELECTION, matches, options, valueLabel } from '../src/catalog/filter.ts';

const dist = new URL('../dist/', import.meta.url);
const read = (p) => readFileSync(new URL(p, dist), 'utf8');

const items = [
  { id: 'a', language: 'Python', kind: 'server', state: 'done', level: 'L2' },
  { id: 'b', language: 'Python', kind: 'server', state: 'wip', level: 'L1' },
  { id: 'c', language: 'TypeScript', kind: 'static', state: 'wip' },
];
const ids = (selected) => items.filter((i) => matches(i, { ...NO_SELECTION, ...selected })).map((i) => i.id);

test('絞り込み: 何も選ばなければ全件、複数の軸は AND。level の無いものは level を選ぶと外れる', () => {
  assert.deepEqual(ids({}), ['a', 'b', 'c']);
  assert.deepEqual(ids({ language: 'Python' }), ['a', 'b']);
  assert.deepEqual(ids({ state: 'wip' }), ['b', 'c']);
  assert.deepEqual(ids({ language: 'Python', state: 'wip' }), ['b']);
  assert.deepEqual(ids({ level: 'L2' }), ['a']);
  assert.deepEqual(ids({ kind: 'static', level: 'L1' }), []);
});

test('絞り込み: 選択肢はデータにある値だけで、重複も空も無い。表示名は日本語', () => {
  assert.deepEqual(options(items, 'language'), ['Python', 'TypeScript']);
  assert.deepEqual(options(items, 'level'), ['L1', 'L2']);
  assert.deepEqual([valueLabel('state', 'wip'), valueLabel('kind', 'static'), valueLabel('language', 'Python')], ['作成中', '静的', 'Python']);
});

test('dist: astro-island があるのは、トップと /lab/directives/ だけ', () => {
  const pages = globSync('**/*.html', { cwd: dist }).filter((f) => /<astro-island\b/.test(read(f)));
  assert.deepEqual(pages.sort(), ['index.html', 'lab/directives/index.html']);
});

test('dist: JS が無くても全カードが見える。操作部品はラベルつきで、JS が動くまで hidden', () => {
  const html = read('index.html');
  const cards = html.match(/<li id="app-[^>]*>/g);
  assert.equal(cards.length, globSync('*/*/app.toml', { cwd: new URL('../../../', import.meta.url) }).length);
  for (const li of cards) assert.doesNotMatch(li, /\bhidden\b/);
  const form = html.match(/<form class="filter[^"]*"[^>]*>[\s\S]*?<\/form>/)[0];
  assert.match(form, /^<form[^>]*\shidden\b/);
  for (const [, label] of AXES) assert.match(form, new RegExp(`<label[^>]*>${label}[\\s\\S]*?<select`));
  assert.match(html, /<p role="status" aria-live="polite" hidden/);
  const buttons = html.match(/<button type="button"[^>]*aria-label="[^"]*の起動コマンドを複写"[^>]*>/g);
  assert.equal(buttons.length, cards.length);
  for (const b of buttons) assert.match(b, /\shidden\b/);
});

test('dist: 絞り込みは client:load、複写は client:visible。比較のページは 5 種を 1 つずつ', () => {
  const directives = (f) => [...read(f).matchAll(/<astro-island\b[^>]*\sclient="([^"]+)"/g)].map((m) => m[1]);
  const top = directives('index.html');
  assert.deepEqual(top, ['load', ...Array(top.length - 1).fill('visible')]);
  assert.ok(top.length > 1);
  assert.deepEqual(directives('lab/directives/index.html').sort(), ['idle', 'load', 'media', 'only', 'visible']);
});
