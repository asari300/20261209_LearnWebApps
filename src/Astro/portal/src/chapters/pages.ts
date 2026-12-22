// 章の画面の純粋な部分。URL、並び、原稿の相対リンクの書き換え。Astro に依存しない。
// id は content/chapters/ からの相対パス（拡張子なし）。ファイル名は <章>-<節>-<slug> で、章と節の組が一意なので全体でも一意
export const chapterHref = (id: string) => `/chapters/${id.split('/').at(-1)}/`;

export const sortSections = <T extends { data: { chapter: number; section: number } }>(entries: T[]) =>
  entries.toSorted((a, b) => a.data.chapter - b.data.chapter || a.data.section - b.data.section);

const escapeHtml = (s: string) => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

// 原稿の相対リンクを、サイトの上で切れない形にする。file はリポジトリの根からの原稿のパス、pages は「パス → URL」。
// サイトにページがあるものは URL に、無いもの（src/・spec/・doc/ のファイルなど）はリンクをやめてパスを文字で添える。
// 原稿の Markdown が描いた <a href="…"> だけを見る（コードの中の <a は &lt; になっている）。
export function rewriteLinks(html: string, file: string, pages: ReadonlyMap<string, string>) {
  return html.replace(/<a href="([^"]*)"([^>]*)>([\s\S]*?)<\/a>/g, (all, href: string, attrs: string, text: string) => {
    if (/^([a-z][a-z0-9+.-]*:|\/|#)/i.test(href)) return all; // 絶対 URL、サイト内の絶対パス、同じページの中
    const url = new URL(href, `file:///${file}`);
    const path = decodeURIComponent(url.pathname.slice(1));
    const page = pages.get(path);
    if (page) return `<a href="${page}${url.hash}"${attrs}>${text}</a>`;
    const shown = escapeHtml(path);
    return text.includes(shown) ? text : `${text}（<code>${shown}</code>）`;
  });
}
