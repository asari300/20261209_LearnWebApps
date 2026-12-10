# S009 `glossary-core-terms`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s009-glossary-core-terms` |
| worktree | `.git-worktree/s009-glossary-core-terms` |
| 章と節 | 第 2 章 2.2 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

用語集の原稿 `content/glossary/<slug>.md` を、見本の 2 語（`http`・`https`）とあわせて 55〜65 語にする（日本語のみ）。契約の `seed.test.json` の 12 語を必ず入れる。全語に一次情報の出典を付け、URL を開いて確かめる。書いたあと、プラン 3.10 の観点で見直して表に残す。解説の下書きと、`CLAUDE.md` の表の更新。

## 決めたこと

- **語の選び方**: プランの 3.9 に従い、契約の 12 語、2 つの完成例が指す語（`json`、`rdf`、`turtle`、`schema-org`、`http-header`、`same-origin-policy`、`xss`）、第 2 章の 6 節の中心の語、各分類の頂点の語（`http`、`html`、`browser`、`database`、`web-framework`）、第 0〜3 章の語（`openapi`、`problem-details`、`hurl`、`git-worktree`、`astro`、`zod` など）の順に拾った。11 個の分類のすべてに 1 語以上。
- **出典を開けなかった語は入れない**: `llm`、`semantic-web`、`knowledge-graph`、`controlled-vocabulary` は、一次情報で定義を確かめられなかったので外した。
- **契約の 12 語**: slug・`ja`・`en`・`category` は `seed.test.json` に合わせ、定義は規則と出典に合わせて書き直した。`alternative`・`implements` は試験の材料なので写さず、`cookie` の `broader: http` も、HTTP の一部とは言えないので `requires: http` にした。`content-security-policy` の `alternative: cors` は目的が違うので写さない。`xss` の `slug` は契約どおり `xss`（プラン 3.5 の `cross-site-scripting` は使わない）。
- **見本の `http`・`https`**: `https` に `requires: [tls]` と別名 `HTTP Secure` を足した。`http` は、初稿で `requires: [tcp]` を足したが、査読で外した（HTTP/3 は QUIC の上で動き、版によらない前提にならない）。`http` の定義は「ブラウザーとサーバー」を「クライアントとサーバー」に直した。出典は変えていない。
- **別名**: 同じ語の `en` と同じ表記の別名（`HTTP Cookie` など）は重複の検査に落ちるので入れない。
- 原稿は、同じ形の定義を揃えて書くため、手元の一時スクリプトで生成した（コミットしない）。生成物の Markdown が正で、あとから手で直してよい。

## やったこと

- `content/glossary/` に 61 語を足した（見本の 2 語とあわせて 63 語）。そのあと、別のエージェントの査読（誤り 0 件、要修正 5 件）の指摘 12 件を直した（2 回目のコミット。`doc/research/glossary-review-2026-12-10.md` の「別のエージェントの査読」）。
- `doc/research/glossary-review-2026-12-10.md`（書いた本人の見直し。別のエージェントの見直しは検収）。
- `content/chapters/02-glossary-ontology/2-2-terms.md`（解説の下書き）。
- `CLAUDE.md` の 2 章の表（用語の原稿の行、`doc/research/` の行）。
- 規則とスキーマ、契約は変えていない。

## 数

語数 63（見本 2 + 新規 61）。

| 分類 | 語数 |
| --- | --- |
| protocol | 11 |
| semantics | 12 |
| data-api | 9 |
| framework | 8 |
| security | 5 |
| dev-process | 5 |
| rendering | 4 |
| infrastructure | 4 |
| ui-ux | 3 |
| hardware | 1 |
| ai | 1 |

関係（保存する向きの数。合計 75。査読の反映後）: `requires` 44、`broader` 10、`related` 12、`implements` 5（3 語から）、`alternative` 4。初稿の合計は 74（`requires` 47、`related` 8）。

出典: 69 件（63 語に 1〜2 件ずつ。査読で `web-framework` と `gpio` に 1 件ずつ足した）。URL は 65 種類で、すべて開いて確かめた（2026-12-10）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `content/glossary/*.md` が 55 語以上、全語に `sources` が 1 個以上 | `validateGlossary` を全語に掛ける小さな確認（63 語、違反 0、出典は最少 1 件） | ○ |
| `mise run portal:check` が 0（用語の検査の違反 0 件） | 終了コード 0。`astro check`・`astro build`・試験 27 件すべて通る | ○ |
| 契約の 12 語が原稿にあり、slug・`ja`・`en`・`category` が一致 | `seed.test.json` と原稿を突き合わせる小さな確認。12 語、不一致 0 | ○ |
| 見直しの表で未裁定が 0 件 | `doc/research/glossary-review-2026-12-10.md`（63 語。「直した」か「裁定」のみ） | ○ |
| `mise run check` が 0 | `LD_LIBRARY_PATH` を付けて実行。終了コード 0 | ○ |
| ステージした差分の漏洩検査 | 下の記録 | 0 件 |

## 残したこと

- 見直しは、書いた本人の分と、別のエージェントの査読（プラン 3.10）の反映。
- 長い RFC・仕様は、冒頭と該当節を取得できた範囲で確かめた（取得ツールの返す抜粋）。全文の通読はしていない。【未確認】: 定義の細部（たとえば `html` の「要素の入れ子」、`json-ld` の `@context`、`csp` の「応答ヘッダー」）は、仕様の該当節を直接は引用できていない。
- 2.3（画面）への申し送り: 本文（Markdown の本体）は 63 語とも空。分類の語数は偏り（hardware と ai は 1 語）がある。`ja` が英語名のままの語（`problem-details`、`json-schema`）がある。
- 2.4 への申し送り: 関係は slug の配列で、対称（`related`・`alternative`）は片側にだけ書いてある。出力で `from < to` にまとめる。
