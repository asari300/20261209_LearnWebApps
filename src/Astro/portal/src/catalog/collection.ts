// 3 つのコレクションを読み、またがる参照を検査して返す（Astro のビルドの中だけで動く。純粋な部分は validate.ts）。
// コレクションの読み込みは並行するので、参照の検査は読み込みの中ではなく、ここ（ページを描くとき）で行う。
import { getCollection } from 'astro:content';
import { formatViolations } from '../glossary/validate.ts';
import { checkRefs } from './validate.ts';

export async function loadCatalog() {
  const [glossary, chapters, showcase] = await Promise.all([getCollection('glossary'), getCollection('chapters'), getCollection('showcase')]);
  const violations = checkRefs(chapters, showcase.map((a) => a.data.id), glossary.map((t) => t.id));
  if (violations.length) throw new Error(formatViolations(violations, '章の参照'));
  return { glossary, chapters, showcase };
}
