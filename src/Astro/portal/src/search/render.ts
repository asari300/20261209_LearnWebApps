// 検索結果を DOM に出す。検索語も索引の値（Pagefind の meta は escape されていない）も、textContent にだけ入れる。
export const LIMIT = 20;
export type Hit = { url: string; meta: { title?: string; definition?: string } };

export function renderResults(doc: Document, status: Element, list: Element, q: string, hits: Hit[], total: number) {
  status.textContent = total
    ? `「${q}」の検索結果: ${total} 件${total > hits.length ? `（上位 ${hits.length} 件を表示）` : ''}`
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
