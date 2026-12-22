---
chapter: 1
section: 5
name: 章の画面と検索
state: wip
apps: [portal]
---

# 1.5 章の画面と検索（下書き）

## この節で学ぶこと

- 動的ルートと `getStaticPaths` で、原稿 1 本につき 1 ページを出す
- `render()` で Markdown の本文を描く
- ビルド時に索引を作る、静的な検索（Pagefind）の使い方と限界

用語のページ（`/glossary/`）は [2.3 Wiki の画面](../02-glossary-ontology/2-3-pages.md) で作った。この節は章の解説と検索を足す。

## 動的ルートと `getStaticPaths`

[src/pages/chapters/[slug].astro](../../../src/Astro/portal/src/pages/chapters/%5Bslug%5D.astro) のファイル名の `[slug]` が、URL の変わる部分になる。静的な出力では、どの URL を出すかをビルドの時に決める必要があるので、`getStaticPaths()` を書く。返した配列の要素 1 つが 1 ページになる。`params` が URL を決め、`props` がページに渡る。

Astro の文書は "Because all routes must be determined at build time, a dynamic route must export a `getStaticPaths()`" と書いている（[Routing](https://docs.astro.build/en/guides/routing/)、確認日 2026-12-23）。

このサイトの URL は `/chapters/<原稿のファイル名>/`（例 `/chapters/1-1-skeleton/`）。ファイル名は章と節の番号で始まり、その組は検査で一意にしてあるので、フォルダ名は URL に入れていない。前後の節は、章と節の順に並べた配列の隣を `props` で渡す。一覧は [src/pages/chapters/index.astro](../../../src/Astro/portal/src/pages/chapters/index.astro) の `/chapters/`。

## `render` で本文を描く

`getCollection` で得た 1 件を `render()` に渡すと、`<Content />` という部品が返る。これを置いた場所に、本文の HTML が出る。文書の言い方では "you can render Markdown and MDX entries to HTML using the render() function from astro:content"（[Content collections](https://docs.astro.build/en/guides/content-collections/)、確認日 2026-12-23）。

原稿の 1 行目の `#` がそのままページの `<h1>` になるので、ページの側では `<h1>` を書かない。

## 原稿の相対リンク

原稿は、リポジトリの中で読めるように、相対のパスでリンクしている。そのまま出すと、サイトの上では行き先が無い。

[MarkdownLinks.astro](../../../src/Astro/portal/src/components/MarkdownLinks.astro) が、`<Content />` を `Astro.slots.render()` で文字列にする。文書の説明は "Asynchronously renders the contents of a slot to a string of HTML."（[Template expressions reference](https://docs.astro.build/en/reference/astro-syntax/)、確認日 2026-12-23）。その文字列の `href` を [pages.ts](../../../src/Astro/portal/src/chapters/pages.ts) の `rewriteLinks` が直す。

| 原稿の行き先 | サイトでの扱い |
| --- | --- |
| ほかの章の原稿（`.md`） | `/chapters/<ファイル名>/` |
| 用語の原稿、`content/glossary/` | `/glossary/<slug>/`、`/glossary/` |
| ほかのファイル（`src/`・`spec/`・`doc/`・`transcripts/` など） | リンクをやめて、リポジトリの中のパスを文字で添える |
| `https:` などの URL、`/` や `#` で始まるもの | そのまま |

ファイルを GitHub へのリンクにしなかったのは、原稿と同じ版がそこにあるとは限らず（push の前は無い）、リポジトリの URL を設定に書くことになるため。

## 静的な検索（Pagefind）

サーバーが無いので、検索の索引はビルドの時に作り、探すのはブラウザーが行う。`package.json` の `build` は `astro build && pagefind --site dist`。[Pagefind](https://pagefind.app/docs/) は、出来上がった `dist/` の HTML を読んで、`dist/pagefind/` に索引と検索のプログラムを書く。

索引に入れる場所は、属性で指す。`data-pagefind-body` がサイトのどこかにあると、"any pages without this attribute will not be indexed."（[Indexing](https://pagefind.app/docs/indexing/)、確認日 2026-12-23）。

| ページ | 索引に入れるもの |
| --- | --- |
| 用語 | 日本語名（`h1`）、英語名、読み、別名、定義 |
| 章の節 | 節の題の 1 行（本文は入れない） |
| トップ、一覧、検索 | 入れない |

日本語は語の間に空白が無いので、切り分けが要る。これは extended 版が受け持ち、npm の `pagefind` はそれを使う（[Multilingual](https://pagefind.app/docs/multilingual/)、[Installation](https://pagefind.app/docs/installation/)、確認日 2026-12-23）。索引の言語は `<html lang="ja">` で決まる。

画面は [src/pages/search.astro](../../../src/Astro/portal/src/pages/search.astro)。フォームは GET で `/search/?q=…` を開き直し、スクリプトが `q` を読んで `/pagefind/pagefind.js` を `import` する。結果は [render.ts](../../../src/Astro/portal/src/search/render.ts) が `createElement` と `textContent` で組み立てる。検索語も、索引から返る `meta` も、HTML として読ませない。`meta` は escape されていない値なので（[Search API](https://pagefind.app/docs/api/)、確認日 2026-12-23）、`innerHTML` に入れると危ない。

JavaScript が無いと検索はできない。用語集と章の一覧へのリンクは、JavaScript なしで使える。

## 名前の一致を足す

Pagefind だけでは、用語の名前をそのまま入れても当たらないことがあった。2026-12-23 に、pagefind 1.6.0 で作った用語 99 語の索引を手元の Node で引き、その語のページが上位 20 件に入るかを数えた。

| 引いた文字 | Pagefind だけ | 名前の一致を足した後 |
| --- | --- | --- |
| 日本語名 | 97 / 99 | 99 / 99 |
| 英語名 | 99 / 99 | 99 / 99 |
| 読み | 93 / 99 | 99 / 99 |
| 別名 | 74 / 74 | 74 / 74 |

たとえば「セマンティックバージョニング」は 0 件だった。索引では 1 語なのに、検索語のほうが細かく切られる（手元の Node の `Intl.Segmenter` では「セマンティック・バー・ジョ・ニ・ン・グ」）。

そこで、ビルドのときに名前だけの一覧 `/search/names.json`（slug・日本語名・英語名・読み・別名。定義は入れない）を [names.json.ts](../../../src/Astro/portal/src/pages/search/names.json.ts) で出し、[render.ts](../../../src/Astro/portal/src/search/render.ts) の `mergeHits` が次のようにする。

- 名前のどれかが検索語で始まる用語を、Pagefind の結果より前に置く（完全一致が先）。大文字小文字と前後の空白は見ない。
- 同じページは 1 回だけ出す。

## 限界

- 定義や節の題の中の長いカタカナ語は、同じ理由で当たらないことがある。名前の一致で補うのは、用語の名前の先頭からの一致だけ。
- ひらがなとカタカナは同じにならない。「ぎゃらりー」は節の題の「ギャラリー」に当たらない。
- 短い検索語（1、2 文字）では、名前の一致が多く並ぶ。
- 章の本文は探せない（節の題だけ）。
- `pnpm dev` では索引が無い。`pnpm build` のあと `pnpm preview` で使う。
- Pagefind は、使っていない付属の UI のファイルも `dist/pagefind/` に書く。出さない設定は、`pagefind --help` と [Configuring the CLI](https://pagefind.app/docs/config-options/)（確認日 2026-12-23）に見当たらなかった。

## `<ClientRouter />` は入れていない

`<ClientRouter />` は、ページの移動をブラウザーの代わりに受け持つ部品（[View transitions](https://docs.astro.build/en/guides/view-transitions/)、確認日 2026-12-23）。入れない理由は 3 つ。

- この節の時点では、検索のほかのページはスクリプトを 1 つも読まず、入れると全ページに JavaScript が増える。1.4 の島が入った今は、トップと `/lab/directives/` も JavaScript を読む。
- まとめたスクリプトは 1 回しか動かない（同じ文書に "are only ever executed once"）。検索の画面は、移動のたびに動かす書き方に変える必要がある。
- 今のページに、移動をまたいで残したい状態は無い。

プランの `transition:name`・`transition:persist` は、残す状態のある島ができてから試す。

## 手元で確かめる

```bash
cd src/Astro/portal
pnpm build
pnpm preview --port 4321   # http://127.0.0.1:4321/search/?q=TLS
```

1. `dist/chapters/1-1-skeleton/index.html` を開き、`<h1>` と前後の節のリンクを読む。
2. 用語を 1 つ足したつもりで、`dist/pagefind/pagefind-entry.json` の `page_count` が何の数かを考える。
3. `/search/?q=<img src=x onerror=alert(1)>` を開き、文字のまま出ることを開発者ツールで見る。

画面の見た目と検索の操作【未確認: ブラウザでの観察はユーザーが行う】。
