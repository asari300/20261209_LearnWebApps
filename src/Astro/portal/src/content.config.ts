import { defineCollection } from 'astro:content';
import { glob, type Loader } from 'astro/loaders';
import { readFileSync } from 'node:fs';
import { parse } from 'yaml';
import { termSchema } from './glossary/schema.ts';
import { formatViolations, validateGlossary } from './glossary/validate.ts';

// 置き場は環境変数 GLOSSARY_DIR（このフォルダからの相対か絶対）で差し替えられる。試験が fixtures を指す。
const base = process.env.GLOSSARY_DIR ?? '../../../content/glossary';

// glob の読み込みのあと、全語をまとめて検査し、違反が 1 件でもあれば全件を出して落とす（dev・build・check の同期で動く）。
// glob は 1 語のスキーマ違反で最初の 1 件だけ throw するので、parseData を包んで、落ちた語は生のまま入れる
// （検査の側が、全語のスキーマ違反を全件まとめて拾う）。
// shortcut: dev で原稿を直したときの再検査はしない（glob の差分読み込みは load を通らない）。再起動で確かめる。
// Astro の frontmatter の読み取りは YAML の timestamp を Date にし、2026-02-31 を 03-03 に繰り上げる。
// 原稿の日付を検査できるよう、frontmatter は同じ YAML を timestamp なし（core スキーマ）で読み直して渡す。
const rawFrontmatter = (filePath: string) => {
  const m = readFileSync(filePath, 'utf8').match(/(?:^\uFEFF?|^\s*\n)---([\s\S]*?\n)---/);
  return m ? parse(m[1]) : undefined;
};
const files = glob({ base, pattern: ['*.md', '!README.md'], generateId: ({ entry }) => entry.replace(/\.md$/, '') });
const glossaryLoader: Loader = {
  name: 'glossary-loader',
  load: async (ctx) => {
    await files.load({
      ...ctx,
      parseData: (e) => {
        const data = rawFrontmatter(e.filePath!) ?? e.data;
        return ctx.parseData({ ...e, data }).catch(() => data as never);
      },
    });
    const entries = [...ctx.store.values()].map((e) => ({ file: `${e.id}.md`, data: e.data }));
    const violations = validateGlossary(entries);
    if (violations.length) throw new Error(formatViolations(violations));
  },
};

const glossary = defineCollection({ loader: glossaryLoader, schema: termSchema });

export const collections = { glossary };
