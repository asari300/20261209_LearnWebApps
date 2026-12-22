---
chapter: 1
section: 4
name: 島と混在
state: wip
apps: [portal]
---

# 1.4 島と混在（下書き）

状態: 下書き（S035、2026-12-23）。用語とカードは、1.7 で足す。ブラウザでの見た目と操作【未確認: ブラウザでの観察はユーザーが行う】。この節の数字は、手元の headless の Chromium と `dist/` で確かめた。

## この節で学ぶこと

- 静的なページの一部だけを動かす「島」
- client ディレクティブ 5 種の違い
- 1 つのページに Svelte と React を混ぜる費用
- 別々の島が連絡する方法

## 島とは

Astro は、部品を HTML と CSS にして出し、JavaScript は指定した部品にだけ付ける。この部品が島（client island）になる。

> An island always runs in isolation from other islands on the page, and multiple islands can exist on a page. Client islands can still share state and communicate with each other, even though they run in different component contexts.

出典: <https://docs.astro.build/en/concepts/islands/>（確認日 2026-12-23）

## このポータルの島

| 島 | 言語 | 指示 | すること |
| --- | --- | --- | --- |
| [GalleryFilter.svelte](../../../src/Astro/portal/src/islands/GalleryFilter.svelte) | Svelte | `client:load` | 言語・種類・状態・目標レベルでカードを絞る |
| [CopyCommand.tsx](../../../src/Astro/portal/src/islands/CopyCommand.tsx)（カードごとに 1 個） | React | `client:visible` | 起動のコマンドをクリップボードに入れる |

どちらも、静的なページへの上乗せにしてある。

- カードは 1.3 のまま Astro が出す。絞り込みの島はカードを描き直さず、`li` の `hidden` を付け外しするだけ。条件の判定は [catalog/filter.ts](../../../src/Astro/portal/src/catalog/filter.ts) の純粋な関数で、Node の単体試験で読む。
- 操作部品は、サーバの HTML では `hidden`。JavaScript が動いてから出す。JavaScript が無ければ、全カードがそのまま見えて、押せないボタンは出ない。
- 「動いた」を知るには、Svelte は `onMount`、React は `useEffect` を使う。どちらもサーバでは動かない。Svelte の文書は "`onMount` does not run inside a component that is rendered on the server."（[Lifecycle hooks](https://svelte.dev/docs/svelte/lifecycle-hooks)）、React の文書は "Effects only run on the client. They don’t run during server rendering."（[useEffect](https://react.dev/reference/react/useEffect)）と書いている（どちらも確認日 2026-12-23）。

島に渡す値は、HTML に書き出せる形でなければならない。文書は、関数は渡せないと書いている（[Passing props to framework components](https://docs.astro.build/en/guides/framework-components/#passing-props-to-framework-components)、確認日 2026-12-23）。絞り込みの島には、カード全体ではなく、絞り込みに使う 5 つの値だけを渡している。

## client ディレクティブ 5 種

`client:only` のほかは、ビルドのときにサーバ側で HTML を描いてから、指示の時機に JavaScript を読んで hydrate（HTML に動きを付ける）する。

> With all client directives except client:only, your component will first render on the server to generate static HTML.

出典: <https://docs.astro.build/en/guides/framework-components/>（確認日 2026-12-23）

| 指示 | 時機（文書の言葉） | 手元の観察 |
| --- | --- | --- |
| `client:load` | "immediately on page load" | 開いてから 135 ms |
| `client:idle` | "once the page is done with its initial load and the requestIdleCallback event has fired" | 138 ms。小さいページでは `load` と差が出なかった |
| `client:visible` | "once the component has entered the user’s viewport" | 画面の外にある間は hydrate せず、スクロールしたら始まった |
| `client:media` | "once a certain CSS media query is met" | 幅 1280px では始まらず、500px に狭めたら始まった |
| `client:only` | "Skips HTML server rendering, and renders the component only on the client." | 137 ms。描くまでは `slot="fallback"` の文 |

文書の引用の出典は <https://docs.astro.build/en/reference/directives-reference/#client-directives>（確認日 2026-12-23）。観察は、`pnpm build` の出力を `127.0.0.1` で配り、headless の Chromium（Playwright 1.65.3）で 2026-12-23 に 1 回行った。時刻は回線と機械で変わる。

比べるページは `/lab/directives/`（[directives.astro](../../../src/Astro/portal/src/pages/lab/directives.astro)）。同じ [HydrationProbe.svelte](../../../src/Astro/portal/src/islands/HydrationProbe.svelte) を 5 つ置き、題と説明の枠は [IslandFrame.astro](../../../src/Astro/portal/src/components/IslandFrame.astro) が静的な HTML で描く。

このページの JavaScript は、5 つが同じ部品なので、合わせて 4 本 46,249 バイトで、開いた直後に全部読まれた。`client:visible` と `client:media` の島がまだ始まっていなくても、同じファイルをほかの島が要るため。時機を遅らせて JavaScript が減るのは、その部品（とその言語の実行時）をほかに誰も使わないときだけ。

### `client:visible` は子の要素を見る

島の外枠 `<astro-island>` は `display: contents` で箱を持たないので、`client:visible` は中の子要素を `IntersectionObserver` で見る（手元の `@astrojs/runtime` 0.1.4 の `dist/internal/client/visible.js` のコメントで確かめた）。子をすべて `hidden` にすると、画面に入ったことにならず、hydrate が始まらない。`CopyCommand` は、外側の `<span>` を隠さず、中のボタンだけを `hidden` にしている。

## Svelte と React の混在の費用

同じ Astro の中で、2 つの言語の部品を使える。

> You can import and render components from multiple frameworks in the same Astro component.

出典: <https://docs.astro.build/en/guides/framework-components/#mixing-frameworks>（確認日 2026-12-23）

代わりに、実行時が言語ごとに 1 式ずつ要る。トップで読む JavaScript のファイル（`_astro/*.js`）を数えた。gzip は、手元で `gzip -9` 相当をかけた値。

| 時点 | 本数 | バイト | gzip |
| --- | --- | --- | --- |
| 島を入れる前 | 0 | 0 | 0 |
| 開いた直後（1280×800。Svelte の島だけ） | 5 | 47,990 | 19,403 |
| カードまでスクロールした後（React の島も） | 8 | 269,404 | 88,686 |

- 増えた分の大半は React の実行時（`react-dom` を含むファイルが 212,427 バイト、`react` が 7,909 バイト）。複写の部品そのものは 1,078 バイト。
- このほかに、島を始めるための小さいスクリプトが HTML に埋め込まれる（トップで 3 個、5,429 バイト）。トップの HTML は 9,364 バイトから 19,348 バイトになった。
- 島の無いページ（用語集、章）は、今も JavaScript を読まない。試験 `test/glossary-pages.test.mjs` が見る。
- 1 個のボタンのために React を足すのは、本番では割に合わない。ここでは混在を学ぶために入れた。

## 島どうしの連絡

島はそれぞれ別の根なので、Svelte の状態も React の状態も、そのままでは共有できない。文書は Nano Stores を勧め、ほかの方法の 1 つに "Sending custom browser events between components" を挙げている（[Share state between islands](https://docs.astro.build/en/recipes/sharing-state-islands/)、確認日 2026-12-23）。このポータルは、依存を足さずに `CustomEvent` を使う。

- React の `CopyCommand` が、複写できたら `document` に `portal:copied`（中身は実装の名前）を出す。
- ほかの `CopyCommand` は、それを受けて自分の「複写した」を消す。クリップボードの中身は 1 つだけだから。
- Svelte の `GalleryFilter` は、同じイベントを受けて、何を複写したかを 1 行出す。

イベントは、出した時に聞いている島にしか届かない。後から hydrate した島は、前の内容を知らない。残したい状態が増えたら、ストアを考える。

## アクセシビリティ

- 絞り込みは `<label>` つきの `<select>` と `<button>` なので、Tab と矢印キーで使える。
- 件数の行は `aria-live="polite"`、複写の結果は `role="status"`。読み上げソフトでの聞こえ方【未確認】。
- 状態は文字で出し、色だけに頼らない。
- 章のマスのリンク先のカードが絞り込みで隠れているときは、絞り込みを解除してから移動する。
- クリップボードに書けるのは secure context だけ（[Clipboard: writeText()](https://developer.mozilla.org/en-US/docs/Web/API/Clipboard/writeText)、確認日 2026-12-23）。書けなかったら、選んで複写するよう文字で伝える。

## 版

| パッケージ | 版 | 公開日（npm の registry） |
| --- | --- | --- |
| `astro` | 7.4.14 | 2026-12-01 |
| `@astrojs/svelte` / `svelte` | 9.1.6 / 5.60.2 | 2026-11-13 / 2026-12-04 |
| `@astrojs/react` / `react`・`react-dom` | 7.1.9 / 19.3.1 | 2026-11-13 / 2026-10-14 |

確認は `pnpm view <名前> time`（2026-12-23）。版はプランの表に合わせた（`react` のほかは、その後の版が出ている）。

プランにある `DevEmbed.astro`（開発中だけ、サーバの実装を iframe に入れる）は作っていない。`app.toml` に待ち受けのポートの項目が無いため。

## 手元で確かめる

```bash
cd src/Astro/portal
pnpm build
pnpm preview --port 4321   # http://127.0.0.1:4321/ と /lab/directives/
```

1. 開発者ツールのネットワークの欄を開いてトップを読み直し、スクロールの前後で増える JavaScript を読む。
2. JavaScript を切って読み直し、カードと操作部品がどうなるかを見る。
3. Tab キーだけで、言語を Python に絞って解除する。

## 小演習

[index.astro](../../../src/Astro/portal/src/pages/index.astro) の `GalleryFilter` の `client:load` を `client:idle` に変えて `pnpm build` し、次の 2 つを前後で比べて書く。先に予想する。

- `dist/_astro/` の JavaScript の本数と大きさ
- 開いてから、絞り込みの操作部品が出るまでの時間（開発者ツールの性能の欄）
