// 用語 1 枚（content/glossary/<slug>.md の frontmatter）のスキーマ。
// 項目名・長さの上限・分類・関係の 5 種は、共通お題の契約（spec/wiki/README.md の 4・7）と同じ。
// 契約に無い chapters・sources は原稿だけの項目。書き方の規則（定義の長さなど）は契約に持ち込まない。
import { z } from 'astro/zod';
import categories from '../../../../../content/glossary/categories.json' with { type: 'json' };

export const SLUG_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
export const CATEGORY_IDS = categories.map((c) => c.id) as [string, ...string[]];

const len = (s: string) => [...s].length; // コードポイントで数える（契約の 7）
const oneLine = (s: string) => !/[\r\n]/.test(s);
const text = z.string().min(1).max(100).refine((s) => s === s.trim(), '前後に空白を置かない').refine(oneLine, '途中に改行を入れない');
const slugs = z.array(z.string().regex(SLUG_RE, 'slug の形でない')).default([]);
// YYYY-MM-DD の文字列で、実在する日。原稿の日付は読み込みの側（content.config.ts）が文字列のまま渡す
// （YAML のパーサーは 2026-02-31 を 03-03 に繰り上げて Date にするので、Date になってからでは見分けられない）。
// Date は、検査を通った出力をもう一度検査にかけるときのため（文字列に戻す）
const realDate = z.string().refine(
  (s) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0, 10) === s,
  'YYYY-MM-DD の、実在する日で書く',
);
const ymd = z.preprocess((v) => (v instanceof Date ? v.toISOString().slice(0, 10) : v), realDate).pipe(z.coerce.date());

export const termSchema = z.strictObject({
  ja: text,
  en: text,
  yomi: z.string().min(1).max(100).regex(/^[ぁ-ゖー]+$/, 'ひらがなと「ー」だけで書く'), // 改行もここで落ちる
  aliases: z.array(text).max(10).default([]),
  definition: z.string().refine((s) => len(s) >= 20 && len(s) <= 160, '20〜160 字で書く（契約の上限は 500）')
    .refine(oneLine, '途中に改行を入れない')
    .refine((s) => s.endsWith('。'), '「。」で終える')
    .refine((s) => s.split('。').length <= 3, '1〜2 文で書く'),
  category: z.enum(CATEGORY_IDS),
  // prefault: 省いたとき、中の各鍵の既定値（[]）も入れる（default だと {} のままになる）
  relations: z.strictObject({ broader: slugs, related: slugs, requires: slugs, alternative: slugs, implements: slugs }).prefault({}),
  chapters: z.array(z.number().int().min(0).max(26)).min(1).refine((a) => new Set(a).size === a.length, '同じ章を 2 回書かない'),
  sources: z.array(z.strictObject({ title: z.string().refine((s) => s.trim() !== '', '空白だけにしない'), url: z.url({ protocol: /^https?$/ }), checked: ymd })).min(1),
});

export type Term = z.output<typeof termSchema>;
