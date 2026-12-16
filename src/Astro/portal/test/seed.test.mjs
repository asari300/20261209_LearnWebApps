// seed.json（src/glossary/seed.ts）と terms.jsonld（src/glossary/jsonld.ts）の試験。dist/ は要らない。
// JSON-LD は @context を文書の中に持つので、展開に網は要らない。documentLoader を「呼ばれたら失敗」にして、網に出ないことも確かめる。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import jsonld from 'jsonld';
import { parse } from 'yaml';
import { termSchema } from '../src/glossary/schema.ts';
import { buildJsonLd } from '../src/glossary/jsonld.ts';
import { buildSeed, toJson } from '../src/glossary/seed.ts';

const dir = new URL('./fixtures/glossary/ok/', import.meta.url);
const entries = readdirSync(dir).sort().map((f) => ({
  slug: f.replace(/\.md$/, ''),
  data: termSchema.parse(parse(readFileSync(new URL(f, dir), 'utf8').match(/^---\n([\s\S]*?)\n---/)[1])),
}));
const categories = [{ id: 'protocol', ja: 'プロトコルと通信', en: 'Protocols and Communication' }];
const seed = buildSeed(entries, categories);
const rows = (type) => seed.relations.filter((r) => r.type === type).map((r) => `${r.from} ${r.to}`);

test('terms は slug の昇順で、入力の並びによらない', () => {
  assert.deepEqual(seed.terms.map((t) => t.slug), ['http', 'http-2', 'http-3', 'https', 'nginx', 'tls']);
  assert.equal(toJson(buildSeed([...entries].reverse(), categories)), toJson(seed));
});

test('対称の関係は、両側に書いても片側だけでも from < to の 1 行', () => {
  assert.deepEqual(rows('alternative'), ['http-2 http-3']); // http-2 と http-3 が両側に書いている
  assert.deepEqual(rows('related'), ['https tls']); // tls だけが書いている（tls > https なので向きが入れ替わる）
  for (const r of seed.relations.filter((r) => ['related', 'alternative'].includes(r.type))) assert.ok(r.from < r.to);
});

test('向きのある関係は書かれた向きのまま。relations は (from, type, to) の昇順で重複が無い', () => {
  assert.deepEqual(rows('implements'), ['nginx http']);
  assert.deepEqual(rows('requires'), ['https tls']);
  const keys = seed.relations.map((r) => `${r.from}\0${r.type}\0${r.to}`);
  assert.deepEqual(keys, [...new Set(keys)].sort());
  assert.equal(seed.relations.length, 7); // broader 3、alternative 1、related 1、requires 1、implements 1
});

test('時刻を含まず、sources の checked は YYYY-MM-DD の文字列', () => {
  for (const t of seed.terms) for (const s of t.sources) assert.match(s.checked, /^\d{4}-\d{2}-\d{2}$/);
  assert.doesNotMatch(toJson(seed), /\d{2}:\d{2}:\d{2}|T\d{2}:/);
  assert.equal(toJson(seed), toJson(buildSeed(entries, categories)));
  assert.ok(toJson(seed).endsWith('}\n'));
});

const noNetwork = { documentLoader: async (url) => { throw new Error(`網に出ようとした: ${url}`); } };
const nquads = async (doc) => (await jsonld.toRDF(doc, { ...noNetwork, format: 'application/n-quads' })).trim().split('\n');

test('JSON-LD は網なしで展開でき、トリプルが 0 より多い', async () => {
  const lines = await nquads(buildJsonLd(seed, 'http://localhost:4321'));
  assert.ok(lines.length > 0);
  const has = (s, p, o) => lines.includes(`<http://localhost:4321/glossary/${s}/> <${p}> <http://localhost:4321/glossary/${o}/> .`);
  const SKOS = 'http://www.w3.org/2004/02/skos/core#', LWA = 'http://localhost:4321/glossary/vocab#';
  assert.ok(has('https', `${SKOS}broader`, 'http'));
  assert.ok(has('https', `${LWA}requires`, 'tls'));
  assert.ok(has('https', `${SKOS}related`, 'tls')); // 保存は from < to の 1 行（逆向きの行は出さない）
  assert.ok(!has('tls', `${SKOS}related`, 'https'));
  assert.ok(has('nginx', `${LWA}implements`, 'http'));
  assert.ok(lines.includes('<http://localhost:4321/glossary/http/> <https://schema.org/termCode> "http" .'));
  assert.ok(lines.some((l) => l.includes('schema.org/DefinedTerm>') && l.includes('<http://localhost:4321/glossary/tls/>')));
});

test('分類の IRI は、索引にある id="category-<id>" を指す（引いて 404 にならない）', () => {
  const doc = buildJsonLd(seed, 'http://localhost:4321')['@graph'];
  const ids = doc.filter((n) => [].concat(n['@type']).includes('skos:ConceptScheme') && n['@id'] !== 'http://localhost:4321/glossary/').map((n) => n['@id']);
  assert.deepEqual(ids, seed.categories.map((c) => `http://localhost:4321/glossary/#category-${c.id}`));
  assert.ok(doc.find((n) => n.termCode === 'http')['skos:inScheme']['@id'].startsWith('http://localhost:4321/glossary/#category-'));
});

test('site の末尾のスラッシュは @id に二重に出ない', async () => {
  const ids = buildJsonLd(seed, 'https://example.org/portal/')['@graph'].map((n) => n['@id']);
  assert.ok(ids.includes('https://example.org/portal/glossary/https/'));
  assert.ok(ids.every((id) => !id.includes('//glossary') && !id.includes('/portal//')));
});
