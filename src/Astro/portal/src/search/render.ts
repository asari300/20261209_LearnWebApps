// 検索結果を DOM に出す。検索語も索引の値（Pagefind の meta は escape されていない）も、textContent にだけ入れる。
export const LIMIT = 20;
export type Hit = { url: string; meta: { title?: string; definition?: string } };
export type Name = { slug: string; ja: string; en: string; yomi: string; aliases: string[] };

const fold = (s: string) => s.trim().toLowerCase();

// 名前（日本語名・英語名・読み・別名）が検索語で始まる用語を、Pagefind の結果より前に置く。完全一致が先。
// Pagefind は長いカタカナ語を索引と違う位置で切ることがあり、名前をそのまま入れても当たらないため。
export function mergeHits(names: Name[], q: string, hits: Hit[]): Hit[] {
  const key = fold(q);
  const matched = names.flatMap((t) => {
    const all = [t.ja, t.en, t.yomi, ...t.aliases].map(fold);
    return key && all.some((n) => n.startsWith(key)) ? [{ t, rank: all.includes(key) ? 0 : 1 }] : [];
  }).sort((a, b) => a.rank - b.rank);
  const front = matched.map(({ t }) => {
    const url = `/glossary/${t.slug}/`;
    return hits.find((h) => h.url === url) ?? { url, meta: { title: t.ja } }; // Pagefind にもあれば、定義つきのほうを使う
  });
  return [...front, ...hits.filter((h) => !front.some((f) => f.url === h.url))];
}

// omitted: Pagefind の結果を LIMIT 件で打ち切った
export function renderResults(doc: Document, status: Element, list: Element, q: string, hits: Hit[], omitted: boolean) {
  status.textContent = hits.length
    ? `「${q}」の検索結果: ${hits.length} 件${omitted ? `（本文の一致は上位 ${LIMIT} 件まで）` : ''}`
    : `「${q}」に当たるページは無い。語を短くするか、下の用語集と章の一覧から探す。`;
  list.replaceChildren(...hits.map(({ url, meta }) => {
    const li = doc.createElement('li');
    const a = doc.createElement('a');
    a.href = url;
    a.textContent = meta.title ?? url;
    li.append(a, url.startsWith('/glossary/') ? '（用語）' : '（章の節）');
    if (meta.definition) {
      const p = doc.createElement('p');
      p.textContent = meta.definition;
      li.append(p);
    }
    return li;
  }));
}
