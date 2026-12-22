// 章の原稿（content/chapters/<NN-slug>/<N-M-slug>.md の frontmatter）と、実装の app.toml のスキーマ。
import { z } from 'astro/zod';
import { SLUG_RE } from '../glossary/schema.ts';

const text = z.string().min(1);
const list = (item: z.ZodType<string>) => z.array(item).refine((a) => new Set(a).size === a.length, '同じ値を 2 回書かない').default([]);
const state = z.enum(['planned', 'wip', 'done']);

export const chapterSchema = z.strictObject({
  chapter: z.number().int().min(0).max(26),
  section: z.number().int().min(1),
  name: text, // 章の一覧に出す題。title にすると markdownlint の MD025（H1 が 2 つ）にかかる
  state,
  apps: list(text), // この節が作る・使う実装の id（app.toml の id）
  terms: list(z.string().regex(SLUG_RE, 'slug の形でない')), // この節の用語の slug
});

// 項目と既定値は契約（spec/wiki/README.md の 13.1）と spec/wiki/run.py に合わせる。
// strictObject にしない: 知らない鍵は run.py と同じく読み飛ばす（章が鍵を足してよい）。
export const appSchema = z.object({
  id: text,
  name: text,
  language: text,
  framework: text,
  kind: z.enum(['server', 'client', 'static']),
  start: text,
  state,
  build: z.string().optional(),
  summary: text.optional(), // カードの短い概要
  level: z.enum(['L0', 'L1', 'L2']).default('L2'), // kind = "server" 以外では意味が無い
});

export type Chapter = z.output<typeof chapterSchema>;
export type App = z.output<typeof appSchema>;
