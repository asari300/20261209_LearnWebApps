---
chapter: 2
section: 3
name: Wiki の画面
state: wip
apps: [portal]
---

# 2.3 Wiki の画面（下書き）

状態: 下書き（S011、2026-12-10）。カードは、記法が決まってから足す。

## この節で学ぶこと

- 動的ルート `[slug].astro` と `getStaticPaths()` で、語の数だけ静的な HTML を出す
- 保存した向きの関係から、逆向き（逆リンク）をビルド時に導く純粋な関数の書き方
- `Intl.Collator('ja')` による五十音の並べ替えと、濁音・小書きの字の扱い
- 依存なしの静的 SVG（座標をビルド時に計算し、色だけに頼らず区別する）
- 1 つの関数から作った JSON-LD を、集合のファイルと各ページの両方に出して食い違わせない

## 動的ルートと `getStaticPaths`

`src/Astro/portal/src/pages/glossary/[slug].astro` は、`getStaticPaths()` が返した配列の要素 1 つにつき、`/glossary/<slug>/` の HTML を 1 枚出す。`params` が URL の `[slug]` に入り、`props` がページへ渡る。静的に出す（`output: 'static'`）ときは、この関数が必須（出典: Astro Routing）。

- 語の一覧は `getCollection('glossary')`。関係の導出と JSON-LD は、全語が要るので `getStaticPaths()` の中で 1 度だけ作り、`props` で配る（63 ページのたびに作り直さない）。
- `@id` の元の `site` は、`getStaticPaths()` には渡らないので `import.meta.env.SITE`（`astro.config.mjs` の `site`）から読む（出典: Astro 環境変数）。
- 同じフォルダの `seed.json.ts`・`terms.jsonld.ts` は静的なファイルのエンドポイント。名前が `[slug]` に当てはまらないので衝突しない。

## 逆リンクの導出

`src/glossary/relations.ts` の `deriveRelations()` は、原稿に保存した 5 種（`broader`・`related`・`requires`・`alternative`・`implements`）から、契約（`spec/wiki/README.md` の 4.1）と同じ 8 個の鍵を作る。

- 向きのある 3 種は、相手の側に逆向きの鍵（`narrower`・`required_by`・`implemented_by`）で入れる。
- 対称の 2 種（`related`・`alternative`）は、相手の側にも同じ鍵で入れる。原稿のどちら側に書いても、両方のページに出る。
- 配列は `Set` で重複を落とし、slug の昇順に並べる（契約の応答と同じ）。空の鍵も残す。画面で「空の種類を出さない」のは、表示の側（`[slug].astro`）の仕事。

逆向きは保存しない、というこの章の方針（食い違いを作らない）が、この関数 1 つで実現している。Astro に依存しないので、`node --test` だけで試験できる（`test/glossary-pure.test.mjs`）。

## 並べ替えと索引の分け方

`src/glossary/groups.ts`。

- 五十音: `yomi` の 1 文字目を `normalize('NFD')` して基底の字に戻し（「が」は「か」＋濁点に分かれる）、小書きの字（「っ」「ゃ」など）を大きい字に直してから、行（あ・か・さ…・わ）を引く。行の中は `new Intl.Collator('ja')` の `compare` で並べる（出典: MDN Intl.Collator）。この並びでは「ー」は直前の母音として扱われ、「あーる」は「あいぴー」より前に来る。
- ABC: `en` を NFKC にして 1 文字目を大文字にし、`A`〜`Z` でなければ `#`（末尾）。並びは `Intl.Collator('en')`（大文字小文字を区別しない。`api` が `Astro` より前）。
- 分類: `categories.json` の順。語が 0 個の分類も見出しを残す。
- `Intl.Collator` は実行する Node の ICU に依存する。ビルド時にだけ使うので、閲覧する側の環境には影響しない。

索引は、3 つの見方を 1 ページの 3 つの節に並べ、ページ内リンク（`#gojuon`・`#abc`・`#category`）で飛ぶ。JavaScript を使わず、キーボードの Tab と Enter だけで辿れる。プランが書く「タブ」は、`role="tab"` と矢印キーの操作を自分で作る必要があり、島も要るので採らなかった。

## 静的 SVG の近傍の図

`src/glossary/neighborhood.ts`（座標）と `src/components/Neighborhood.astro`（描画）。

- 中心の語を真ん中に置き、つながる語を楕円の上に、真上から時計回りに等間隔で置く。点は語ごとに 1 つ。複数の関係でつながる語は、種類を全部持つ（線の見た目は先頭の種類）。
- 文字は点の外側へ逃がす（右半分は左寄せ、左半分は右寄せ、真上と真下は点の上下）。長い名前は幅を数えて切り、全文は `<title>` に残す。
- 種類は色・線の形（実線・破線・点線・一点鎖線）・点のそばの文字（「上位」など）の 3 つで区別する。色だけに頼らない（出典: WCAG 2.2 の 1.4.1「色の使用」の解説）。色は `global.css` の変数で、明暗の両方の背景に 4.5 以上の対比（手元で計算）。
- 代わりの文: `<svg role="img" aria-labelledby>` の `<title>`・`<desc>`（`describeNeighborhood()` が作る、種類ごとの語の並び）。図の中の語は子要素として読まれないので、辿るためのリンクは図の上の「関係」の一覧にある（出典: MDN SVG `<title>`）。
- 依存は足していない。SVG の文字列は Astro のテンプレートで組む。

## 1 語分の JSON-LD

`termJsonLd()`（`jsonld.ts`）は、`terms.jsonld` の元になる `buildJsonLd()` の `@graph` から、その語の節を取り出して `@context` をつけるだけ。`<script type="application/ld+json" set:html={…}>` で埋め込み、`<` は `<` に直す（`</script>` で閉じられないように）。試験が、各ページの JSON-LD が `terms.jsonld` の該当の節と一致することを見る。

## 出典（2026-12-10 に確認）

- Astro Routing（動的ルートと `getStaticPaths()`）: <https://docs.astro.build/en/guides/routing/>
- Astro 環境変数（`import.meta.env.SITE`）: <https://docs.astro.build/en/guides/environment-variables/>
- MDN `Intl.Collator`: <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/Collator>
- MDN SVG `<title>`: <https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/title>
- WCAG 2.2 Understanding 1.4.1 Use of Color: <https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html>
