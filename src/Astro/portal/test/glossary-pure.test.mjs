// 画面の純粋な部分（逆向きの導出、索引の分け方、近傍の座標）の試験。Astro も dist/ も要らない。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deriveRelations, KEYS } from '../src/glossary/relations.ts';
import { abcLetter, groupByAbc, groupByCategory, groupByKana, kanaRow } from '../src/glossary/groups.ts';
import { canDraw, describeNeighborhood, layoutNeighborhood, MAX_NEIGHBORS, W, H } from '../src/glossary/neighborhood.ts';

const none = { broader: [], related: [], requires: [], alternative: [], implements: [] };
const term = (slug, relations = {}) => ({ slug, relations: { ...none, ...relations } });
const terms = [
  term('http'),
  term('https', { broader: ['http'], requires: ['tls'] }),
  term('tls'),
  term('nginx', { implements: ['http'], alternative: ['apache'], related: ['http'] }),
  term('apache', { related: ['tls'] }),
];
const d = deriveRelations(terms);

test('契約と同じ 8 個の鍵を、空でも全部出す', () => {
  for (const t of terms) assert.deepEqual(Object.keys(d.get(t.slug)), [...KEYS]);
  assert.deepEqual(d.get('tls').broader, []);
});

test('向きのある 3 種は逆向きを導く', () => {
  assert.deepEqual(d.get('http').narrower, ['https']);
  assert.deepEqual(d.get('tls').required_by, ['https']);
  assert.deepEqual(d.get('http').implemented_by, ['nginx']);
  assert.deepEqual(d.get('nginx').implements, ['http']);
  assert.deepEqual(d.get('https').broader, ['http']); // 逆向きを導いても、書いた側は変わらない
});

test('対称の 2 種は、どちらの側に書いても両方に出る', () => {
  assert.deepEqual(d.get('apache').alternative, ['nginx']);
  assert.deepEqual(d.get('nginx').alternative, ['apache']);
  assert.deepEqual(d.get('http').related, ['nginx']);
  assert.deepEqual(d.get('tls').related, ['apache']);
});

test('配列は slug の昇順で、重複しない', () => {
  const both = deriveRelations([term('a', { related: ['b', 'c'] }), term('b', { related: ['a'] }), term('c')]);
  assert.deepEqual(both.get('a').related, ['b', 'c']);
  assert.deepEqual(both.get('b').related, ['a']);
  assert.deepEqual(both.get('c').related, ['a']);
});

test('五十音: 濁音・半濁音・小書きの字・長音は行に分ける（演習 4）', () => {
  const row = (y) => kanaRow(y).id;
  assert.equal(row('がっこう'), 'ka');
  assert.equal(row('ぱ'), 'ha');
  assert.equal(row('っ'), 'ta');
  assert.equal(row('ゔぁ'), 'a');
  assert.equal(row('ゃ'), 'ya');
  assert.equal(row('ん'), 'wa');
  assert.equal(row('ー'), 'other');
});

test('五十音: 行の順に並び、行の中は Intl.Collator(ja) の順、語の無い行は出さない', () => {
  const g = groupByKana([
    { slug: 'c', yomi: 'さーばー' }, { slug: 'a', yomi: 'あいぴー' }, { slug: 'b', yomi: 'あーる' }, { slug: 'x', yomi: 'ーx' },
  ]);
  assert.deepEqual(g.map((x) => x.group.id), ['a', 'sa', 'other']);
  assert.deepEqual(g[0].items.map((t) => t.slug), ['b', 'a']); // ー は直前の母音として並ぶ（あーる < あいぴー）
});

test('ABC: 英字は大文字にそろえ、英字でないものは # で末尾', () => {
  assert.equal(abcLetter('iOS'), 'I');
  assert.equal(abcLetter('3D'), '#');
  assert.equal(abcLetter('Étude'), 'E'); // 分音記号は落とす
  const g = groupByAbc([{ slug: 'a', en: '3D' }, { slug: 'b', en: 'zod' }, { slug: 'c', en: 'Astro' }, { slug: 'd', en: 'api' }]);
  assert.deepEqual(g.map((x) => x.group.label), ['A', 'Z', '#']);
  assert.deepEqual(g[0].items.map((t) => t.slug), ['d', 'c']); // api < Astro（大文字小文字を区別しない並び）
});

test('分類: categories の順で、語の無い分類も残す', () => {
  const g = groupByCategory([{ slug: 'a', yomi: 'あ', category: 'ai' }], [{ id: 'protocol' }, { id: 'ai' }]);
  assert.deepEqual(g.map((x) => [x.category.id, x.items.length]), [['protocol', 0], ['ai', 1]]);
});

test('近傍: 同じ語が複数の関係でつながるとき、点は 1 つで種類を全部持つ。座標は図の中に収まる', () => {
  const names = { http: 'HTTP', tls: 'TLS', nginx: 'nginx', apache: 'とても長い名前のウェブサーバーの用語' };
  const { nodes } = layoutNeighborhood(d.get('nginx'), (s) => names[s]);
  assert.deepEqual(nodes.map((n) => [n.slug, n.kinds]), [['http', ['related', 'implements']], ['apache', ['alternative']]]);
  assert.ok(nodes.every((n) => n.x > 0 && n.x < W && n.y > 0 && n.y < H));
  assert.match(nodes[1].label, /…$/);
  assert.equal(nodes[1].name, names.apache); // 全文は name に残る
  assert.match(describeNeighborhood('nginx', d.get('nginx'), (s) => names[s]), /仕様: HTTP/);
  assert.equal(layoutNeighborhood(d.get('tls'), (s) => s).nodes.length, 2);
});

test('近傍: つながる語が 24 を超えると図を出さない（0 のときも出さない）', () => {
  const empty = Object.fromEntries(KEYS.map((k) => [k, []]));
  const many = (n, key = 'related') => ({ ...empty, [key]: Array.from({ length: n }, (_, i) => `t${i}`) });
  assert.equal(MAX_NEIGHBORS, 24);
  assert.equal(canDraw(many(24)), true);
  assert.equal(canDraw(many(25)), false);
  assert.equal(canDraw(empty), false);
  assert.equal(canDraw({ ...many(24), required_by: ['t0'] }), true); // 同じ語は 1 つと数える
  assert.equal(canDraw({ ...many(24), required_by: ['x'] }), false);
  assert.equal(canDraw(d.get('http')), true);
});
