// 用語の配列と分類から、共通お題の seed.json の中身（spec/wiki/seed.schema.json の形）を作る純粋な関数。
// Astro にも時刻にも依存しない。同じ入力は、いつ・どこで作っても同じ出力になる（差分が安定する）。
import type { Term } from './schema.ts';

export type SeedEntry = { slug: string; data: Term };
export type Category = { id: string; ja: string; en: string };
export type Relation = { from: string; type: string; to: string };
export type Seed = ReturnType<typeof buildSeed>;

const SYMMETRIC = new Set(['related', 'alternative']);
const cmp = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0); // コードポイントの順（契約の from < to と同じ）
const ymd = (d: Date) => d.toISOString().slice(0, 10); // YAML の日付は UTC の 0 時で読まれる

export function buildSeed(entries: SeedEntry[], categories: Category[]) {
  const sorted = [...entries].sort((a, b) => cmp(a.slug, b.slug));
  // 対称の関係は、どちら側に書かれていても from < to の 1 行にまとめる（Map の鍵で重複を落とす）
  const rows = new Map<string, Relation>();
  for (const { slug, data } of sorted) {
    for (const [type, targets] of Object.entries(data.relations)) {
      for (const target of targets) {
        const [from, to] = SYMMETRIC.has(type) && target < slug ? [target, slug] : [slug, target];
        rows.set(`${from}\0${type}\0${to}`, { from, type, to });
      }
    }
  }
  return {
    version: 1 as const,
    categories: categories.map(({ id, ja, en }) => ({ id, ja, en })),
    terms: sorted.map(({ slug, data: t }) => ({
      slug, ja: t.ja, en: t.en, yomi: t.yomi, aliases: t.aliases, definition: t.definition, category: t.category,
      chapters: t.chapters,
      sources: t.sources.map((s) => ({ title: s.title, url: s.url, checked: ymd(s.checked) })),
    })),
    relations: [...rows.values()].sort((a, b) => cmp(a.from, b.from) || cmp(a.type, b.type) || cmp(a.to, b.to)),
  };
}

// ファイルに書く形（インデント 2、末尾に改行 1 つ）。エンドポイントと spec/wiki/seed.json の一致の確認が同じ形を使う
export const toJson = (value: unknown) => `${JSON.stringify(value, null, 2)}\n`;
