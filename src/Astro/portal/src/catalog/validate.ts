// 章の原稿と app.toml の検査。Astro に依存しない純粋な関数で、違反を全件まとめて返す（src/glossary/validate.ts と同じ作り）。
import type { z } from 'astro/zod';
import type { Violation } from '../glossary/validate.ts';
import { appSchema, chapterSchema, type Chapter } from './schema.ts';

export type Entry = { id: string; data: unknown };

// スキーマを通った件だけを返し、落ちた件は out に積む
function parsed<S extends z.ZodType>(entries: Entry[], schema: S, fileOf: (id: string) => string, out: Violation[]) {
  return entries.flatMap(({ id, data }) => {
    const r = schema.safeParse(data);
    if (r.success) return [{ id, file: fileOf(id), data: r.data as z.output<S> }];
    for (const i of r.error.issues) out.push({ code: 'schema', file: fileOf(id), message: `${i.path.join('.') || '(全体)'}: ${i.message}` });
    return [];
  });
}

const duplicates = (items: { file: string }[], keyOf: (i: number) => string, code: string, out: Violation[]) => {
  const files = new Map<string, string[]>();
  items.forEach(({ file }, i) => files.set(keyOf(i), [...(files.get(keyOf(i)) ?? []), file]));
  for (const [key, fs] of files) if (fs.length > 1) out.push({ code, file: fs.sort()[0], message: `「${key}」が重複している: ${fs.join('、')}` });
};

const sorted = (out: Violation[]) => out.sort((x, y) => x.file.localeCompare(y.file) || x.code.localeCompare(y.code) || x.message.localeCompare(y.message));

// id は content/chapters/ からの相対パス（拡張子なし）。例 01-astro-portal/1-1-skeleton
export function validateChapters(entries: Entry[]): Violation[] {
  const out: Violation[] = [];
  const ok = parsed(entries, chapterSchema, (id) => `${id}.md`, out);
  for (const { id, file, data: { chapter, section } } of ok) {
    if (!new RegExp(`^0*${chapter}-[^/]+/${chapter}-${section}-`).test(id)) {
      out.push({ code: 'path', file, message: `chapter ${chapter}・section ${section} が、置き場 <NN-slug>/<章>-<節>-<slug>.md と合わない` });
    }
  }
  duplicates(ok, (i) => `${ok[i].data.chapter}.${ok[i].data.section}`, 'duplicate-section', out);
  return sorted(out);
}

// id は src/ からの相対のフォルダ。例 Python/wiki-stdlib
export function validateApps(entries: Entry[]): Violation[] {
  const out: Violation[] = [];
  const ok = parsed(entries, appSchema, (id) => `${id}/app.toml`, out);
  for (const { id, file, data } of ok) {
    if (data.id !== id.split('/').at(-1)) out.push({ code: 'id', file, message: `id「${data.id}」がフォルダ名と違う` });
  }
  duplicates(ok, (i) => ok[i].data.id, 'duplicate-id', out);
  return sorted(out);
}

// コレクションをまたぐ参照: 章が挙げる実装の id と用語の slug が実在するか
export function checkRefs(chapters: { id: string; data: Chapter }[], appIds: string[], termSlugs: string[]): Violation[] {
  const apps = new Set(appIds), terms = new Set(termSlugs);
  return sorted(chapters.flatMap(({ id, data }) => [
    ...data.apps.filter((a) => !apps.has(a)).map((a) => ({ code: 'unknown-app', file: `${id}.md`, message: `apps の「${a}」が無い` })),
    ...data.terms.filter((t) => !terms.has(t)).map((t) => ({ code: 'unknown-term', file: `${id}.md`, message: `terms の「${t}」が無い` })),
  ]));
}
