// 章の原稿と app.toml の検査（src/catalog/）の単体試験。dist/ は要らない。
// ビルドが落ちることの確認は build.test.mjs（test/fixtures/content/）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chapterProgress, countBy } from '../src/catalog/progress.ts';
import { appSchema } from '../src/catalog/schema.ts';
import { checkRefs, validateApps, validateChapters } from '../src/catalog/validate.ts';

const chapter = (id, data = {}) => ({ id, data: { chapter: 1, section: 1, name: 'x', state: 'wip', ...data } });
const app = (id, data = {}) => ({ id, data: { id: 'x', name: 'x', language: 'x', framework: 'x', kind: 'server', start: 'true', state: 'wip', ...data } });
const codes = (vs) => vs.map((v) => `${v.file}:${v.code}`);

test('章: 通る例は違反 0 件', () => {
  assert.deepEqual(validateChapters([chapter('01-a/1-1-a', { apps: ['x'], terms: ['http'] }), chapter('01-a/1-2-b', { section: 2 })]), []);
});

test('章: スキーマ・置き場・節の重複を全件返す', () => {
  const got = validateChapters([
    chapter('01-a/1-1-a'),
    chapter('01-a/1-1-b'),
    chapter('02-b/1-3-c', { section: 3 }),
    chapter('01-a/1-4-d', { section: 4, apps: ['x', 'x'], terms: ['Bad_Slug'], chapters: 1 }),
  ]);
  assert.deepEqual(codes(got), [
    '01-a/1-1-a.md:duplicate-section',
    '01-a/1-4-d.md:schema', '01-a/1-4-d.md:schema', '01-a/1-4-d.md:schema',
    '02-b/1-3-c.md:path',
  ]);
});

test('app.toml: level の省略は L2（run.py と同じ）。知らない鍵は捨てる', () => {
  const data = appSchema.parse({ ...app('P/x').data, extra: 1 });
  assert.equal(data.level, 'L2');
  assert.ok(!('extra' in data));
});

test('app.toml: 必須の欠け・値の誤り・id とフォルダ名の違い・id の重複を返す', () => {
  assert.deepEqual(validateApps([app('Python/x')]), []);
  assert.deepEqual(codes(validateApps([app('Python/x'), app('Rust/x'), app('Rust/y'), app('Go/z', { start: undefined, kind: 'lab', level: 'L9' })])), [
    'Go/z/app.toml:schema', 'Go/z/app.toml:schema', 'Go/z/app.toml:schema',
    'Python/x/app.toml:duplicate-id',
    'Rust/y/app.toml:id',
  ]);
});

test('参照: 章が挙げる実装の id と用語の slug が無ければ全件返す', () => {
  const chapters = [{ id: '01-a/1-1-a', data: { apps: ['x', 'no-app'], terms: ['http', 'no-term'] } }];
  assert.deepEqual(codes(checkRefs(chapters, ['x'], ['http'])), ['01-a/1-1-a.md:unknown-app', '01-a/1-1-a.md:unknown-term']);
});

test('進み具合: 章は 0〜26 の 27 個。解説の節と、その章が挙げる実装がすべて done のときだけ done', () => {
  const ch = (chapter, section, state, apps = []) => ({ data: { chapter, section, state, apps } });
  const got = chapterProgress(
    [ch(1, 1, 'done', ['a']), ch(1, 2, 'done', ['a']), ch(2, 1, 'done', ['a', 'b']), ch(3, 1, 'planned'), ch(4, 1, 'planned', ['b']), ch(5, 2, 'wip')],
    [{ id: 'a', state: 'done' }, { id: 'b', state: 'wip' }],
  );
  assert.equal(got.length, 27);
  assert.deepEqual(got.slice(0, 7).map((c) => c.state), ['none', 'done', 'wip', 'planned', 'wip', 'wip', 'none']);
  assert.deepEqual([got[1].sections, got[1].apps, got[2].apps], [2, ['a'], ['a', 'b']]);
});

test('進み具合: 値ごとの件数', () => {
  assert.deepEqual(countBy(['done', 'wip', 'done'], ['planned', 'wip', 'done']), [['planned', 0], ['wip', 1], ['done', 2]]);
});
