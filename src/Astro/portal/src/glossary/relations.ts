// 保存する 5 種の関係から、逆向きを含む 8 種を導く純粋な関数（Astro に依存しない）。
// 8 個の鍵と並び（slug の昇順）は、共通お題の契約（spec/wiki/README.md の 4.1）の応答と同じ。
export const STORED = ['broader', 'related', 'requires', 'alternative', 'implements'] as const;
export const KEYS = ['broader', 'narrower', 'related', 'requires', 'required_by', 'alternative', 'implements', 'implemented_by'] as const;
export type RelationKey = (typeof KEYS)[number];
export type Derived = Record<RelationKey, string[]>;

// 向きのある 3 種の、逆向きの鍵。対称の 2 種は自分自身
const INVERSE: Record<(typeof STORED)[number], RelationKey> = {
  broader: 'narrower', related: 'related', requires: 'required_by', alternative: 'alternative', implements: 'implemented_by',
};

// 画面の呼び名（label）と、図の中で使う短い呼び名（short）
export const LABELS: Record<RelationKey, { label: string; short: string }> = {
  broader: { label: '上位', short: '上位' },
  narrower: { label: '下位', short: '下位' },
  related: { label: '関連', short: '関連' },
  requires: { label: '前提', short: '前提' },
  required_by: { label: 'この語を前提にする語', short: '前提にされる' },
  alternative: { label: '代替', short: '代替' },
  implements: { label: '仕様', short: '仕様' },
  implemented_by: { label: '実装', short: '実装' },
};

export const cmp = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0); // コードポイントの順（契約の slug の昇順。seed.ts の from < to も同じ）

export type RelationInput = { slug: string; relations: Record<(typeof STORED)[number], string[]> };

export function deriveRelations(terms: RelationInput[]): Map<string, Derived> {
  const sets = new Map(terms.map((t) => [t.slug, Object.fromEntries(KEYS.map((k) => [k, new Set<string>()])) as Record<RelationKey, Set<string>>]));
  for (const { slug, relations } of terms) {
    for (const type of STORED) {
      for (const target of relations[type]) {
        sets.get(slug)![type].add(target);
        sets.get(target)?.[INVERSE[type]].add(slug); // 対称の 2 種は相手の側にも入る。参照切れは検査（validate.ts）が先に落とす
      }
    }
  }
  return new Map([...sets].map(([slug, s]) => [slug, Object.fromEntries(KEYS.map((k) => [k, [...s[k]].sort(cmp)])) as Derived]));
}
