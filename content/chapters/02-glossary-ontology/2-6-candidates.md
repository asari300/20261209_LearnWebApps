---
chapter: 2
section: 6
name: 用語の候補の統合
state: wip
terms: [controlled-vocabulary, thesaurus, taxonomy]
---

# 2.6 用語の候補の統合（下書き）

状態: 下書き（S037、2026-12-23）。

## この節で学ぶこと

- 章ごとに挙げた用語の候補を 1 つの表にまとめ、同じ語を 1 つの slug に寄せる
- 正典の slug の決め方。同義語の統合と、多義語の分割

## 結果

表は [doc/research/glossary-candidates.tsv](../../../doc/research/glossary-candidates.tsv)。27 枚の章プランの 6 節から集めた（2026-12-23）。

| 段階 | 件数 |
| --- | --- |
| 章プランの 6 節に書かれた数（延べ） | 996 |
| slug が同じものを 1 つに | 930 |
| 同じ slug の分割（2 増）、関係の例にだけあった語（4 増） | 936 |
| 別の slug の同義語を統合（22 行が `merged`） | 914 |
| そのうち、用語集にある | 89 |
| そのうち、まだ無い | 825 |
| 候補に無いが用語集にある（表に足した） | 25 |

表の行は 961（`merged` を除くと 939）。

## 列

| 列 | 中身 |
| --- | --- |
| `slug`、`ja`、`en` | `en` は用語集にある語だけ。無い語は、書くセッションが原稿で決める |
| `category` | 用語集にある語はその分類。無い語は**仮**（章の割り当てと語ごとの見立て） |
| `chapters` | 挙げた章（統合先には、負けた語の章も足す） |
| `canonical` | 統合先の slug。空なら自分が正典 |
| `status` | `in-glossary`、`candidate`、`merged` |
| `gap` | 分類の名前から置き場を予想できない語の組（[分類の見直し](../../../doc/research/glossary-category-review-2026-12-23.md)） |

## 正典の slug の決め方

1. 英語名を小文字とハイフンにする。略語の方が仕様や公式で使われるなら略語（`http`、`cors`）。
2. 用語集にある slug が勝つ（`model-context-protocol` → `mcp`、`http-cookie` → `cookie`、`status-code` → `http-status-code`）。
3. 略語と正式名、単数と複数の組は 1 つにする（`mpa` → `multi-page-application`、`server-islands` → `server-island`）。
4. 製品や言語ごとの呼び名は、同じ概念なら 1 つにする（`on-demand-rendering` → `server-side-rendering`、`authenticity-token` → `csrf-token`）。負けた表記は、正典の語を書くときに `aliases` に入れる。
5. 版の違いは別の語にする（`argon2` と `argon2id`、`webgl` と `webgl2`）。
6. **同じ綴りで意味が違う語は、分野で修飾して分ける。**

| 元 | 分けた・改めた slug | 理由 |
| --- | --- | --- |
| `layout`（1 章・5 章） | `astro-layout`、`layout` | Astro の部品と、ブラウザの描画の段階 |
| `bundler`（5 章・12 章） | `bundler`、`ruby-bundler` | JavaScript の道具と、Ruby の依存管理 |
| `adapter`（1 章） | `astro-adapter` | GPU アダプタ（`gpu-adapter`）と紛れる |
| `token`（23 章） | `token-llm` | 認証のトークンと紛れる |
| `h3`（7 章） | `h3-js` | `http-3` の別名 `h3` と重なる |
| `active-record`（11 章のパターン） | `active-record-pattern` に数える | 12 章の `active-record` は Rails の部品 |

`resource`、`index`、`module`、`provider`、`session` のような一般的な slug は、今は衝突が無いのでそのままにした。書くときに別の分野の語とぶつかったら、同じ規則で修飾する。

## 使い方

- 章のセッションは、語を書く前にこの表を引く。`canonical` があれば、その slug で書く。
- 表に無い語を足すときは、表にも行を足す。
- `mise run glossary:test` が、slug の重複、正典どうしの `ja`・`en` の重複（正規化のあと）、統合先の有無を確かめる。`status` が用語集の現状に遅れていても落ちない（ほかの章のセッションが語を足すたびに直さなくてよいように）。

## 小演習

1. `mcp-server` を `mcp` に統合すべきかを、3.4 の規則（[章のプラン](../../../doc/plan/chapters/02-glossary-ontology.md)）で判定し、理由を 1 行で書く。
2. `glossary-candidates.tsv` に `ja` が同じ 2 行を作り、`mise run glossary:test` が落ちることを確かめてから戻す。
