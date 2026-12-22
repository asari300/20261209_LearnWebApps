---
chapter: 2
section: 2
name: 初期の用語
state: wip
---

# 2.2 初期の用語（下書き）

状態: 下書き（S009、2026-12-10）。カードは、記法が決まってから足す。

## この節で学ぶこと

- 定義を、出典の文面を写さず、見出し語を使わずに、1〜2 文で書く
- 出典を、一次情報から選び、開いて確かめた日を付ける
- 5 種の関係を、「一種か一部か」「学習の順序か」といった問いで使い分ける

原稿は [content/glossary/](../../glossary/)。書き方の規則は [README](../../glossary/README.md)、検査は 2.1（[2-1-schema.md](2-1-schema.md)）。初期の語は 63 語で、分類は 11 個すべてに 1 語以上ある。

## 定義の書き方

定義は「その語が何か」を言う文で、見出し語は使わない。次の 2 語を比べる。

- `tcp`: 「ネットワーク上の 2 つの端末の間で、データを順序どおりに、欠けなく届けるための接続型のプロトコル。」。種類（プロトコル）と、他との違い（順序・欠けなし・接続型）を書く。
- `url`: 「リソースを指し示すだけでなく、その置き場も分かる URI の種類。」。上位の語（URI）を使って、違いだけを言う。上位の語を定義に入れるのはよい。見出し語（URL）を入れないのが規則。

出典に書いてあることを、自分の言葉で言い直す。たとえば `nginx` は、nginx.org の機能の列挙（HTTP サーバー、リバースプロキシ、メール、TCP・UDP のプロキシ）を、1 文に畳んである。「高速」「軽量」のような評価は書かない。

仕様の状態や版は、定義に書かない。`wcag` の定義は「2.2 版」とは書かず、「検証できる達成基準と、A・AA・AAA の適合の度合いを定める W3C の指針」と性質を書く。版は出典のタイトルに出す。

## 出典の付け方

1 語に 1 個以上。RFC、W3C、WHATWG、MDN、公式の文書の順に選ぶ。`checked` は、URL を開いて定義と合うことを確かめた日。

- 出典が複数ある語もある。`url` は RFC 3986（URL は URI の一部）と WHATWG の URL Standard。`owl` は Overview と Primer。
- 開けなかった、または定義と合うか確かめられなかった語は、入れない。今回は `llm`、`semantic-web` などを外した（理由は [見直しの記録](../../../doc/research/glossary-review-2026-12-10.md)）。
- 出典を開いて、**定義より先に言い過ぎていないか**を見る。`owl` の初稿には「制約」とあったが、開いた範囲に書いてなかったので削った。

## 関係の選び方

| 鍵 | 問い | 実例 |
| --- | --- | --- |
| `broader` | 「X は Y の一種か一部」と言えるか | `url` → `uri`、`nginx` → `web-server`、`rdf-triple` → `rdf` |
| `requires` | X を学ぶ前に Y を知っておくか | `csrf` → `cookie`、`cors` → `same-origin-policy`、`iri` → `uri` |
| `related` | 階層でも前提でもない連想か | `csrf` ↔ `xss`、`json-ld` ↔ `schema-org`、`owl` ↔ `rdfs` |
| `alternative` | 同じ目的に使える別の選択肢か | `json-ld` ↔ `turtle`、`static-site-generation` ↔ `server-side-rendering` |
| `implements` | X は、仕様 Y を実装したソフトウェアか機能か | `nginx` → `http`、`browser` → `html`・`css`・`dom` |

迷ったときの目安。

- 「一種か一部」と言えなければ `broader` にしない。`cookie` は HTTP の状態を持つ仕組みだが、HTTP の一部とは言い切れないので、`requires: [http]` にした（契約の試験データは `broader`）。
- `requires` は学習の順序なので、仕様の依存と同じとは限らない。`tls` は `tcp` の上で説明するので `requires: [tcp]`。`https` は `tls` を使う形だが、TLS を実装した製品ではないので `implements` ではなく `requires`。
- `implements` は緩い読み。`sqlite` は SQL を実装するが、全部ではない。実装の完全さまでは求めない。
- `related` は、`broader` でたどって届く相手には使えない（`related-overlaps-broader`）。

契約の `seed.test.json` の 12 語は、`slug`・`ja`・`en`・`category` を合わせた。関係は内容として正しいものだけを写し、試験の材料の `alternative`・`implements` は写していない。

## 見直し

書いたあとで、プランの 3.10 の観点（定義・出典・`broader`・`requires`・分類）で 1 語ずつ見直し、表に残した。書いた本人の見直しでは同じ見落としをするので、別のエージェントにも査読してもらった。指摘の例: `http` の `requires: [tcp]` は、HTTP/3 が QUIC の上で動くので外した（`requires` は、特定の版に限らず、学習の順序として自然な前提に使う）。`web-framework` の定義は、サーバー側だけを指していたので、クライアント側も含めて広げた（下位の語 `astro` が `broader` に挙げていたため）。
