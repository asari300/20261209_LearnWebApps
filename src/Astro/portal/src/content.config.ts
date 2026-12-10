import { defineCollection } from 'astro:content';
import { glob, type Loader } from 'astro/loaders';
import { termSchema } from './glossary/schema.ts';
import { formatViolations, validateGlossary } from './glossary/validate.ts';

// 置き場は環境変数 GLOSSARY_DIR（このフォルダからの相対か絶対）で差し替えられる。試験が fixtures を指す。
const base = process.env.GLOSSARY_DIR ?? '../../../content/glossary';

// glob の読み込みのあと、全語をまとめて検査し、違反が 1 件でもあれば全件を出して落とす（dev・build・check の同期で動く）。
// glob は 1 語のスキーマ違反で最初の 1 件だけ throw するので、parseData を包んで、落ちた語は生のまま入れる
// （検査の側が、全語のスキーマ違反を全件まとめて拾う）。
// shortcut: dev で原稿を直したときの再検査はしない（glob の差分読み込みは load を通らない）。再起動で確かめる。
const files = glob({ base, pattern: ['*.md', '!README.md'], generateId: ({ entry }) => entry.replace(/\.md$/, '') });
const glossaryLoader: Loader = {
  name: 'glossary-loader',
  load: async (ctx) => {
    await files.load({
      ...ctx,
      parseData: (e) => ctx.parseData(e).catch(() => e.data as never),
    });
    const entries = [...ctx.store.values()].map((e) => ({ file: `${e.id}.md`, data: e.data }));
    const violations = validateGlossary(entries);
    if (violations.length) throw new Error(formatViolations(violations));
  },
};

const glossary = defineCollection({ loader: glossaryLoader, schema: termSchema });

export const collections = { glossary };
