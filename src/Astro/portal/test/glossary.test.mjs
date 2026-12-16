// 用語集の検査（src/glossary/validate.ts）の試験。dist/ は要らない（pnpm build の前でも通る）。
// 落ちる例は test/fixtures/glossary/<case>/ の Markdown。1 つの検査が、期待した違反だけを出すことを確かめる。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { parse } from 'yaml';
import { normalize, validateGlossary } from '../src/glossary/validate.ts';

const root = new URL('./fixtures/glossary/', import.meta.url);
const load = (dir) =>
  readdirSync(new URL(`${dir}/`, root)).sort().map((file) => {
    const text = readFileSync(new URL(`${dir}/${file}`, root), 'utf8');
    return { file, data: parse(text.match(/^---\n([\s\S]*?)\n---/)[1]) };
  });
const found = (dir) => validateGlossary(load(dir)).map((v) => `${v.file}:${v.code}`);

test('通る例: 6 語（関係の 5 種、別名、対称の関係の両側書き）に違反が 0 件', () => {
  assert.deepEqual(validateGlossary(load('ok')), []);
});

// ディレクトリ → 出るはずの「ファイル:検査」の全部
const bad = {
  'bad-slug-format': ['Bad_Slug.md:slug'],
  'bad-slug-key': ['a.md:schema'], // frontmatter に slug は書けない（strictObject）
  'bad-unknown-term': ['a.md:unknown-term'],
  'bad-self-reference': ['a.md:self-reference'],
  'bad-duplicate-relation': ['a.md:duplicate-relation'],
  'bad-cycle-broader': ['a.md:cycle'],
  'bad-cycle-requires': ['a.md:cycle'],
  'bad-related-broader': ['a.md:related-overlaps-broader'],
  'bad-related-broader-indirect': ['c.md:related-overlaps-broader'],
  'bad-alternative-broader': ['a.md:related-overlaps-broader'], // alternative は skos:related の部分プロパティ
  'bad-date-unquoted': ['a.md:schema'], // 引用符なしの 2026-02-31（YAML のパーサーが 03-03 に繰り上げる日付）
  'bad-duplicate-name': ['a.md:duplicate-name'],
  'bad-duplicate-alias': ['a.md:duplicate-alias'],
  'bad-duplicate-alias-in-term': ['a.md:duplicate-alias'],
  'bad-alias-is-name': ['a.md:duplicate-alias'],
  // ascii-boundary.md は通る（IP は description の中に当たらない）
  'bad-definition': [
    'contains-name.md:definition-contains-name', 'no-period.md:schema', 'over-contract.md:schema',
    'three-sentences.md:schema', 'too-long.md:schema', 'too-short.md:schema',
  ],
  'bad-fields': [
    'alias-newline.md:schema', 'aliases-too-many.md:schema', 'category-missing.md:schema', 'category-unknown.md:schema',
    'chapters-duplicate.md:schema', 'chapters-empty.md:schema', 'chapters-range.md:schema', 'definition-newline.md:schema',
    'en-newline.md:schema', 'ja-newline.md:schema', 'name-too-long.md:schema', 'relation-key.md:schema',
    'source-date-nonexistent.md:schema', 'source-date.md:schema', 'source-title-blank.md:schema', 'source-url.md:schema',
    'sources-empty.md:schema', 'yomi-katakana.md:schema', 'yomi-newline.md:schema',
  ],
};
for (const [dir, expected] of Object.entries(bad)) {
  test(`落ちる例: ${dir}`, () => assert.deepEqual(found(dir), expected));
}

test('閉路の道筋が a → b → c → a の形で出る', () => {
  const m = validateGlossary(load('bad-cycle-requires'))[0].message;
  assert.match(m, /a → b → c → a/);
});

test('違反は全件まとめて返る（bad-fields は 19 件）', () => {
  assert.equal(validateGlossary(load('bad-fields')).length, 19);
});

test('すり抜けやすい frontmatter は、理由が分かる文で落ちる', () => {
  const msg = (dir, file) => validateGlossary(load(dir)).find((v) => v.file === file).message;
  assert.match(msg('bad-fields', 'source-date-nonexistent.md'), /sources\.0\.checked: YYYY-MM-DD の、実在する日/);
  assert.match(msg('bad-date-unquoted', 'a.md'), /実在する日/);
  assert.match(msg('bad-fields', 'chapters-duplicate.md'), /chapters: 同じ章を 2 回/);
  assert.match(msg('bad-fields', 'source-title-blank.md'), /sources\.0\.title: 空白だけ/);
  for (const f of ['ja', 'en', 'alias', 'definition']) assert.match(msg('bad-fields', `${f}-newline.md`), /途中に改行/);
});

test('alternative と broader の重なりは、メッセージに alternative と出る', () => {
  assert.match(validateGlossary(load('bad-alternative-broader'))[0].message, /^alternative の「b」は broader でも届く/);
});

test('slug の重複（同じファイル名が 2 つ）', () => {
  const { data } = load('ok').find((e) => e.file === 'http.md'); // 関係を持たない語
  assert.deepEqual(validateGlossary([{ file: 'http.md', data }, { file: 'http.md', data }]).map((v) => v.code), ['duplicate-slug']);
});

test('予約語 new は slug にできない', () => {
  const { data } = load('ok').find((e) => e.file === 'http.md'); // 関係を持たない語
  assert.deepEqual(validateGlossary([{ file: 'new.md', data }]).map((v) => v.code), ['slug']);
});

test('正規化: NFKC・小文字・空白とハイフンと中黒を除く・カタカナをひらがなに', () => {
  assert.equal(normalize('ＪＳＯＮ-LD'), 'jsonld');
  assert.equal(normalize('サーバー'), normalize('さーばー'));
  assert.equal(normalize('ハイパー・テキスト'), 'はいぱーてきすと');
});
