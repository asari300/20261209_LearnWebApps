// 用語集の原稿の検査。Astro に依存しない純粋な関数で、違反を全件まとめて返す。
// 1 語の形（型・長さ・書き方の規則）は schema.ts、語どうしの関係（参照・閉路・重複）はここ。
import { SLUG_RE, termSchema, type Term } from './schema.ts';

export type Entry = { file: string; data: unknown }; // file はファイル名（http.md）、data は frontmatter
export type Violation = { code: string; file: string; message: string };

// 重複の検査用の正規化（plan 3.4）: NFKC → 小文字 → 空白・ハイフン・中黒を除く → カタカナをひらがなに
export const normalize = (s: string) =>
  s.normalize('NFKC').toLowerCase().replace(/[\s\-・]/g, '').replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60));

// 英数字の名前は語の切れ目で探す（IP が description の中に当たらないように）
const contains = (text: string, name: string) => {
  const [t, n] = [text.normalize('NFKC').toLowerCase(), name.normalize('NFKC').toLowerCase()];
  return /^[\x20-\x7e]+$/.test(n) ? new RegExp(`(?<![a-z0-9])${n.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}(?![a-z0-9])`).test(t) : t.includes(n);
};

// 有向グラフの閉路を、a → b → a の形の道筋で返す（深さ優先。戻り辺ごとに 1 本）
function findCycles(graph: Map<string, string[]>): string[][] {
  const found: string[][] = [], state = new Map<string, 1 | 2>(), stack: string[] = [];
  const visit = (n: string) => {
    state.set(n, 1);
    stack.push(n);
    for (const m of graph.get(n) ?? []) {
      if (state.get(m) === 1) found.push([...stack.slice(stack.indexOf(m)), m]);
      else if (!state.has(m)) visit(m);
    }
    stack.pop();
    state.set(n, 2);
  };
  for (const n of [...graph.keys()].sort()) if (!state.has(n)) visit(n);
  return found;
}

const reach = (graph: Map<string, string[]>, from: string) => {
  const seen = new Set<string>(), todo = [...(graph.get(from) ?? [])];
  for (let n = todo.pop(); n !== undefined; n = todo.pop()) if (!seen.has(n)) (seen.add(n), todo.push(...(graph.get(n) ?? [])));
  return seen;
};

export function validateGlossary(entries: Entry[]): Violation[] {
  const out: Violation[] = [];
  const add = (code: string, slug: string, message: string) => out.push({ code, file: `${slug}.md`, message });
  const slugOf = (file: string) => file.replace(/\.md$/, '');
  const terms = new Map<string, Term>(); // スキーマを通った語
  const known = new Set<string>(); // ファイル名が slug の形の語（スキーマに落ちた語も含む。参照切れの連鎖を避ける）

  for (const { file, data } of entries) {
    const slug = slugOf(file);
    const ok = file.endsWith('.md') && SLUG_RE.test(slug) && slug.length <= 64 && slug !== 'new';
    if (!ok) out.push({ code: 'slug', file, message: 'ファイル名は <slug>.md（英小文字・数字・ハイフン、64 字まで、new 以外）' });
    else if (known.has(slug)) add('duplicate-slug', slug, `slug「${slug}」が重複している`);
    else known.add(slug);
    const parsed = termSchema.safeParse(data);
    if (parsed.success) {
      if (ok) terms.set(slug, parsed.data);
    } else {
      for (const i of parsed.error.issues) out.push({ code: 'schema', file, message: `${i.path.join('.') || '(全体)'}: ${i.message}` });
    }
  }

  for (const [slug, t] of terms) {
    for (const name of [t.ja, t.en]) if (contains(t.definition, name)) add('definition-contains-name', slug, `定義に見出し語「${name}」を含めない`);
  }

  // ja・en・別名の重複（語をまたぐ重複と、別名の重複）
  const labels = new Map<string, { slug: string; alias: boolean }[]>();
  for (const [slug, t] of terms) {
    for (const [name, alias] of [[t.ja, false], [t.en, false], ...t.aliases.map((a) => [a, true] as const)] as const) {
      labels.set(normalize(name), [...(labels.get(normalize(name)) ?? []), { slug, alias }]);
    }
  }
  for (const [key, ls] of labels) {
    const slugs = [...new Set(ls.map((l) => l.slug))].sort();
    const aliases = ls.filter((l) => l.alias).length;
    // 1 語の中の ja と en が同じ表記なのは許す（JSON-LD など）ので、名前は何個あっても 1 と数える。別名が重なれば重複
    const inOneTerm = (ls.length > aliases ? 1 : 0) + aliases;
    if (slugs.length > 1 || inOneTerm > 1) {
      add(aliases ? 'duplicate-alias' : 'duplicate-name', slugs[0], `表記「${key}」（正規化後）が重複している: ${slugs.join('、')}`);
    }
  }

  // 関係: 参照先・自己参照・同じ先の二重書き。閉路の検査用に、有効な辺だけのグラフも作る
  const graphs = { broader: new Map<string, string[]>(), requires: new Map<string, string[]>() };
  const related: [string, string, string][] = []; // related と alternative（SKOS では alternative も skos:related の部分プロパティ）
  for (const [slug, t] of terms) {
    for (const [kind, targets] of Object.entries(t.relations)) {
      if (new Set(targets).size < targets.length) add('duplicate-relation', slug, `relations.${kind} に同じ先が 2 回ある`);
      for (const to of new Set(targets)) {
        if (to === slug) add('self-reference', slug, `relations.${kind} が自分自身を指している`);
        else if (!known.has(to)) add('unknown-term', slug, `relations.${kind} の先「${to}」が無い`);
        else if (kind === 'broader' || kind === 'requires') graphs[kind].set(slug, [...(graphs[kind].get(slug) ?? []), to]);
        else if (kind === 'related' || kind === 'alternative') related.push([slug, to, kind]);
      }
    }
  }
  for (const kind of ['broader', 'requires'] as const) {
    for (const c of findCycles(graphs[kind])) add('cycle', c[0], `${kind} が閉路になっている: ${c.join(' → ')}`);
  }
  // SKOS の整合条件: related と alternative（skos:related の部分プロパティ）は、broader をたどって届く相手と重ならない
  for (const [a, b, kind] of related) {
    if (reach(graphs.broader, a).has(b) || reach(graphs.broader, b).has(a)) add('related-overlaps-broader', a, `${kind} の「${b}」は broader でも届く（階層の相手は ${kind} にしない）`);
  }

  // related・alternative は対称。両側に書いてもよい（出力で from < to の 1 行にまとめる）ので、違反にしない
  return out.sort((x, y) => x.file.localeCompare(y.file) || x.code.localeCompare(y.code) || x.message.localeCompare(y.message));
}

export const formatViolations = (vs: Violation[], what = '用語集の原稿') =>
  `${what}に違反が ${vs.length} 件ある:\n${vs.map((v) => `  ${v.file}: [${v.code}] ${v.message}`).join('\n')}`;
