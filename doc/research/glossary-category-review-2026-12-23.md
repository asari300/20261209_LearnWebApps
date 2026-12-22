# 分類 11 個に収まらない語の調べと案（S037、2026-12-23）

決めていない。`categories.json` と契約は変えていない。

## 数え方

対象は [glossary-candidates.tsv](glossary-candidates.tsv) の正典の 939 語（`merged` を除く）。分類の日本語名を読んで「この語はそこにある」と予想できないものを `gap` 列に組の名前で印を付けた。章プランの割り当て（[02 の 3.3](../plan/chapters/02-glossary-ontology.md)）に従えば置ける語も、名前が語を説明しなければ数える。1 人の見立てで、別の人が数えると変わる。

## 結果

57 語（6.1%）。うち用語集にある語は 6（`spaced-repetition`・`cloze-deletion`・`fsrs`・`anki`・`anki-note-type`・`genanki`）。

| 組（`gap`） | 語数 | 例 | 今の置き場（仮） |
| --- | --- | --- | --- |
| `observability` 観測と性能の指標 | 23 | `trace`、`metric`、`percentile-latency`、`lcp` | `dev-process`、`rendering` |
| `learning` 学習と記憶、Anki | 18 | `forgetting-curve`、`fsrs`、`anki-deck` | `ui-ux`、`dev-process`、`data-api` |
| `os` OS の基礎 | 7 | `system-call`、`page-cache`、`file-permission` | `hardware`、`infrastructure` |
| `architecture` 設計の様式 | 4 | `local-first`、`eventual-consistency` | `infrastructure`、`ai` |
| `web-content` サイトの内容 | 3 | `wiki`、`backlink`、`slug` | `data-api` |
| `license` ライセンス | 2 | `bsl-license`、`mpl-2-0` | `infrastructure` |

S033 が挙げた Anki 関係の 8 語のうち、`mathjax`（`rendering`）と `guid`（`data-api`）は今の分類で説明できるので数えていない。

## 案

| 案 | 中身 | 変わるもの | 良い点 | 悪い点 |
| --- | --- | --- | --- | --- |
| (a) 今のまま | 近い分類に置く | 無し | 契約も実装も触らない | 57 語が分類から探しにくい。語が増えるほど `dev-process` が雑多になる |
| (b) 分類を足す | 例: `learning` 学習と記憶（18）、`observability` 観測と性能（23） | `categories.json`、`spec/wiki/` の `schema.sql` の CHECK、`openapi.yaml` の enum と `info.version`、`seed.schema.json`、`seed.test.json`、`tools/check_spec.py`、README の版（1.2.0。README の 12 は分類の追加を「副」とする）、全実装の試験のやり直し、既存の語の移し替えと `seed.json`、章プランの「11 個で固定」 | 41 語に合う置き場ができる | 作り済みの SQLite は CHECK を作り直す必要がある。残り 16 語は解決しない。スーパーバイザーの承認が要る |
| (c1) 定義を広げる（名前はそのまま） | 分類ごとの「入るもの」を `content/glossary/README.md` に書く（例: `dev-process` に観測と学習の道具、`infrastructure` に OS） | 文書だけ | 契約は変わらない。書き手の迷いは減る | 画面の名前は変わらないので、読む人には予想できないまま |
| (c2) 名前を広げる | 例: 「開発の流れ・テスト・観測」。`id` は変えない | `categories.json`、`seed.test.json`、`seed.json`、`spec/wiki/README.md` の一覧と版、章プラン | CHECK と enum は変わらない | 学習の語は、名前を広げても自然な置き場が無い |

## 作業者の見立て（提案。決定はしていない）

今すぐは (c1)。契約を変える価値が出るのは、観測の語（26 章）か学習の語を実際に何十語も書くとき。(b) をやるなら、`spec/wiki/` を触るほかのセッションと重ならない順番で、`learning` と `observability` を 1 回にまとめる。

## 【未確認】

- `category` 列の仮の割り当ては、語の定義を出典で確かめずに付けた。各章のセッションが原稿を書くときに直す。
