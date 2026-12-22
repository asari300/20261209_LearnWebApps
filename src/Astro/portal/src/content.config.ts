import { defineCollection } from 'astro:content';
import { glob, type Loader } from 'astro/loaders';
import { existsSync, readFileSync } from 'node:fs';
import { basename, dirname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';
import { appSchema, chapterSchema } from './catalog/schema.ts';
import { validateApps, validateChapters } from './catalog/validate.ts';
import { termSchema } from './glossary/schema.ts';
import { formatViolations, validateGlossary, type Violation } from './glossary/validate.ts';

// 置き場は環境変数 GLOSSARY_DIR（このフォルダからの相対か絶対）で差し替えられる。試験が fixtures を指す。
const base = process.env.GLOSSARY_DIR ?? '../../../content/glossary';

// Astro の frontmatter の読み取りは YAML の timestamp を Date にし、2026-02-31 を 03-03 に繰り上げる。
// 原稿の日付を検査できるよう、frontmatter は同じ YAML を timestamp なし（core スキーマ）で読み直して渡す。
const rawFrontmatter = (filePath: string) => {
  const m = readFileSync(filePath, 'utf8').match(/(?:^\uFEFF?|^\s*\n)---([\s\S]*?\n)---/);
  return m ? parse(m[1]) : undefined;
};
// glob の読み込みのあと、コレクションの全件をまとめて検査し、違反が 1 件でもあれば全件を出して落とす（dev・build・check の同期で動く）。
// glob は 1 件のスキーマ違反で最初の 1 件だけ throw するので、parseData を包んで、落ちた件は生のまま入れる
// （検査の側が、全件のスキーマ違反をまとめて拾う）。
// shortcut: dev でファイルを直したときの再検査はしない（glob の差分読み込みは load を通らない）。再起動で確かめる。
function checkedGlob(
  options: Parameters<typeof glob>[0],
  what: string,
  check: (entries: { id: string; data: unknown }[]) => Violation[],
  read?: (filePath: string, data: object, root: URL) => unknown,
  fresh = false, // true: 原稿が同じでも毎回読み直す（原稿の外のファイルを見る read のため）
): Loader {
  const files = glob(options);
  return {
    name: 'checked-glob-loader',
    load: async (ctx) => {
      if (fresh) ctx.store.clear();
      await files.load({
        ...ctx,
        parseData: (e) => {
          const data = (read?.(e.filePath!, e.data, ctx.config.root) ?? e.data) as typeof e.data;
          return ctx.parseData({ ...e, data }).catch(() => data as never);
        },
      });
      const violations = check([...ctx.store.values()].map((e) => ({ id: e.id, data: e.data })));
      if (violations.length) throw new Error(formatViolations(violations, what));
    },
  };
}

const glossary = defineCollection({
  loader: checkedGlob(
    { base, pattern: ['*.md', '!README.md'], generateId: ({ entry }) => entry.replace(/\.md$/, '') },
    '用語集の原稿',
    (entries) => validateGlossary(entries.map((e) => ({ file: `${e.id}.md`, data: e.data }))),
    rawFrontmatter,
  ),
  schema: termSchema,
});

// 章の原稿。*/*.md なので、下の階層の transcripts/ は入らない
const chapters = defineCollection({
  loader: checkedGlob(
    { base: process.env.CHAPTERS_DIR ?? '../../../content/chapters', pattern: '*/*.md', generateId: ({ entry }) => entry.replace(/\.md$/, '') },
    '章の原稿',
    validateChapters,
  ),
  schema: chapterSchema,
});

// サムネイル（scripts/shoot.py が撮ってコミットする）があれば、image() が読める app.toml からの相対パスを足す
const withThumbnail = (filePath: string, data: object, root: URL) => {
  const png = fileURLToPath(new URL(`src/assets/thumbs/${basename(dirname(filePath))}.png`, root));
  return existsSync(png) ? { ...data, thumbnail: relative(dirname(filePath), png) } : data;
};

// 成果物のカード。原稿は置かず、各実装の src/<言語>/<名前>/app.toml を読む（doc/plan/README.md の 7.2）。
// TOML は Astro の glob が拡張子 .toml のデータとして読むので、依存は足さない
const showcase = defineCollection({
  loader: checkedGlob(
    { base: process.env.APPS_DIR ?? '../../../src', pattern: '*/*/app.toml', generateId: ({ entry }) => entry.replace(/\/app\.toml$/, '') },
    'app.toml ',
    validateApps,
    withThumbnail,
    true,
  ),
  schema: ({ image }) => appSchema.extend({ thumbnail: image().optional() }),
});

export const collections = { glossary, chapters, showcase };
