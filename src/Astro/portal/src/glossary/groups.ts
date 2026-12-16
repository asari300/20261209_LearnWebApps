// 索引の 3 つの見方（五十音・ABC・分類）に語を分ける純粋な関数。並べ替えは Intl.Collator。
type ByKana = { slug: string; yomi: string };
type ByAbc = { slug: string; en: string };
type ByCategory = { slug: string; yomi: string; category: string };

// 行の 1 文字目から行を引く。濁音・半濁音は NFD で基底の字に戻し、小書きの字は大きい字に直してから引く
export const KANA_ROWS = [
  { id: 'a', label: 'あ', chars: 'あいうえお' }, { id: 'ka', label: 'か', chars: 'かきくけこ' },
  { id: 'sa', label: 'さ', chars: 'さしすせそ' }, { id: 'ta', label: 'た', chars: 'たちつてと' },
  { id: 'na', label: 'な', chars: 'なにぬねの' }, { id: 'ha', label: 'は', chars: 'はひふへほ' },
  { id: 'ma', label: 'ま', chars: 'まみむめも' }, { id: 'ya', label: 'や', chars: 'やゆよ' },
  { id: 'ra', label: 'ら', chars: 'らりるれろ' }, { id: 'wa', label: 'わ', chars: 'わをん' },
];
const SMALL: Record<string, string> = { ぁ: 'あ', ぃ: 'い', ぅ: 'う', ぇ: 'え', ぉ: 'お', っ: 'つ', ゃ: 'や', ゅ: 'ゆ', ょ: 'よ', ゎ: 'わ', ゕ: 'か', ゖ: 'け' };
const OTHER = { id: 'other', label: 'その他' };

export function kanaRow(yomi: string) {
  const c = yomi.normalize('NFD')[0] ?? '';
  const base = SMALL[c] ?? c;
  return KANA_ROWS.find((r) => r.chars.includes(base)) ?? OTHER;
}

export const abcLetter = (en: string) => {
  const c = en.normalize('NFKD')[0]?.toUpperCase() ?? ''; // NFKD: É は E と結合文字に分かれ、先頭の E が残る
  return /^[A-Z]$/.test(c) ? c : '#';
};

const ja = new Intl.Collator('ja'), enc = new Intl.Collator('en');
const by = <T extends { slug: string }>(key: (t: T) => string, c: Intl.Collator) => (a: T, b: T) => c.compare(key(a), key(b)) || (a.slug < b.slug ? -1 : 1);

function group<T, G extends { id: string }>(items: T[], pick: (t: T) => G, order: (a: G, b: G) => number) {
  const m = new Map<string, { group: G; items: T[] }>();
  for (const t of items) {
    const g = pick(t);
    (m.get(g.id) ?? m.set(g.id, { group: g, items: [] }).get(g.id)!).items.push(t);
  }
  return [...m.values()].sort((a, b) => order(a.group, b.group));
}

// 空の行・文字は出さない（出すのは語が 1 つ以上ある群だけ）
export function groupByKana<T extends ByKana>(terms: T[]) {
  const rank = (g: { id: string }) => KANA_ROWS.findIndex((r) => r.id === g.id) >>> 0; // その他は末尾（-1 >>> 0 が最大）
  return group(terms, (t) => kanaRow(t.yomi), (a, b) => rank(a) - rank(b)).map((g) => ({ ...g, items: g.items.sort(by((t) => t.yomi, ja)) }));
}

export function groupByAbc<T extends ByAbc>(terms: T[]) {
  const pick = (t: T) => ({ id: abcLetter(t.en) === '#' ? 'other' : abcLetter(t.en), label: abcLetter(t.en) });
  return group(terms, pick, (a, b) => (a.id === 'other' ? 1 : b.id === 'other' ? -1 : enc.compare(a.id, b.id)))
    .map((g) => ({ ...g, items: g.items.sort(by((t) => t.en, enc)) }));
}

// categories.json の順。語の無い分類も出す（空の見出しを残して、分類が 11 個で固定なことが見える）
export function groupByCategory<T extends ByCategory, C extends { id: string }>(terms: T[], categories: C[]) {
  return categories.map((c) => ({ category: c, items: terms.filter((t) => t.category === c.id).sort(by((t) => t.yomi, ja)) }));
}
