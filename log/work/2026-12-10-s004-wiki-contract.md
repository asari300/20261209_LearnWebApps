# S004 `wiki-contract`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s004-wiki-contract` |
| worktree | `.git-worktree/s004-wiki-contract` |
| 章と節 | 第 0 章 0.3（共通お題の契約） |
| セッション記録 | まだ無い（検収のあとにスーパーバイザーが保存する） |

## 依頼

全フレームワークの実装が従う用語集 Wiki の契約（文書とデータ）を `spec/wiki/` に作る。項目名は README 7.1 の読み替え（`ja`・`en`・`yomi`・`definition`・`category`・`relations` の 5 種）に従う。契約テスト（Hurl）、`run.py`、基準実装、`build_seed.py`、`seed.json` 本体は作らない。

## 決めたこと

README 7.1 と依頼で決まっていたもの:

- 項目は `slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`・`relations`（5 種）だけ。`body`・`specs` は無い。検証は必須と長さだけ。`seed.json` は `terms` と `relations` を別の配列にする。

このセッションで決めたもの:

- 応答の `relations` は 8 個の鍵を常に出す: `broader`・`narrower`・`related`・`requires`・`required_by`・`alternative`・`implements`・`implemented_by`。各要素は `{slug, ja}`。要求は保存する 5 個だけ。理由: 第 2 章の 3.2 の 5 種と逆向きの表示が 1 対 1 に対応し、実装が分岐を持たずに済む。
- 対称の関係（`related`・`alternative`）は、`source < target` の 1 行に正規化して保存し、PUT は「この語を含む組」をすべて入れ替える。理由: 「相手の側から入れた関係」が PUT で消えない問題を避け、要求と応答の `related` が同じ集合になる。向きのある 3 種は「この語から出る行」だけを入れ替える。`schema.sql` の CHECK で `source < target` を守らせた。
- SQLite は 3 表（`terms`・`aliases`・`relations`）。第 2 章の案から、`categories` の表（11 個は CHECK にした）と、`aliases_json`・`chapters_json`・`sources_json` の列を減らした。`updated_at` も持たない（契約の項目に無いので）。`aliases` は昇順に返す（入力の順を持つ列を避けるため）。
- 長さ: `slug` 1〜64、`ja`・`en`・`yomi` 1〜100、`aliases` 0〜10 個で各 1〜100、`definition` 1〜500。`definition` の上限 500 は第 2 章の 160 字より大きく取った（原稿の規則を契約に持ち込まないため）。`yomi` は必須だが文字の種類を問わない。
- エラーは 409 と 422 だけ `errors`（`[{field, code}]`）を必須にした。400・404・415 は標準の Problem Details だけ（拡張の `code` は持たない。実装の手間を減らすため）。HTML の `slug` 重複は 422（フォームの再表示）、JSON は 409。
- `slug` に `new` は使えない（`/terms/new` と重なるため）。コードは `invalid_format`。
- 一覧の要素は `slug`・`ja`・`en`・`yomi`・`category`・`definition`。`category` の絞り込みは契約に入れない。
- OpenAPI は 3.2.0 のまま。`@redocly/cli` 2.89.0 は 3.2 を読め、3.9.0 は「Unsupported」、未知のキーは「not expected」と検査する（3.1 に下げる必要が無い）。`security: []` をルートに置いた（L2 の API にログインが無いため。置かないと recommended の `security-defined` が error）。
- `seed.schema.json` は `chapters`・`sources`・`categories` を任意で許し、それ以外の鍵は拒む。`seed.test.json` は 3 つとも載せた（読み飛ばせるかを確かめるため）。
- `seed.test.json` の関係は 15 行（`broader` 2、`related` 3、`requires` 8、`alternative` 1、`implements` 1）。12 語に自然な `alternative`・`implements` が無いので、試験の材料として置いた（README の 10 に明記）。分類は 3 種（`protocol`・`security`・`infrastructure`）。
- 検査の道具: `spec:check`（`spec/wiki/tools/check_spec.py`）。依存は `jsonschema` と `pyyaml` を根の dev 依存に足した（`uv.lock` に記録）。標準ライブラリだけでは JSON Schema を検査できないため。

## やったこと

- 新規: `spec/wiki/{README.md,openapi.yaml,schema.sql,seed.schema.json,seed.test.json,assets/wiki.css,tools/check_spec.py}`
- `mise.toml`: `"npm:@redocly/cli" = "2.89.0"`、タスク `spec:lint`・`spec:check`、`check` から呼ぶ。`mise.lock` と `.mise/locks/npm-redocly-cli/` を更新。
- `pyproject.toml`・`uv.lock`: dev 依存 `jsonschema`・`pyyaml`。
- `CLAUDE.md`: 2 章の `spec/wiki/` の行、3 章（ツール・タスク）、4 章（契約）。
- `doc/plan/chapters/00-foundation.md`: 0.3 の行、タスク表（`spec:seed` を `spec:check` に）、4 章の冒頭に「古い項目名は `spec/wiki/README.md` を正とする」を足した。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `spec:lint` の error 0 | `mise run spec:lint` | ○ 終了コード 0（error 0、warning 0） |
| `seed.test.json` が `seed.schema.json` に合う。参照が閉じている | `mise run spec:check` | ○ 終了コード 0（terms=12、relations=15） |
| `schema.sql` が通る | `sqlite3 :memory: < spec/wiki/schema.sql` | ○ 終了コード 0 |
| 読み込んで外部キーの違反 0 | `spec:check` の `PRAGMA foreign_key_check` | ○ 0 件 |
| 古い項目名が残らない | `grep -nwiE 'title\|reading\|summary\|body\|specs\|prerequisite' spec/wiki` | ○ 契約の項目としては 0 件。残るのは正当な別物: Problem Details の `title`、OpenAPI の `info.title`・`summary`（OpenAPI の予約語）、`seed.test.json` の `sources[].title`（第 2 章の形）、`wiki.css` の `body` セレクタ |
| 検査が壊れたデータで落ちる | 壊した写し（分類・関係の先）に `check_spec.py` | ○ 終了コード 1、9 件の NG（一時の写しで確認） |
| `mise run check` | `mise run check` | ○ 終了コード 0（md:lint 0 件、フックの試験 36 件 OK） |

- ステージした差分の漏洩検査: 0 件（finish-session の 3 の手順）

## 残したこと

- 契約テスト（Hurl）、`run.py`、基準実装、`app.toml` の形は 0.4（`wiki-reference-stdlib`）。
- 0.4 へ: 検索と関係の導出の期待値は、`seed.test.json` から数える。`%` の検索は 0 件（どの語にも `%` を含めていない）。`new` の slug、CSRF の 403、`aliases` の昇順と重複除去、PUT による対称の関係の入れ替え、応答の 8 個の鍵をテストに入れる。
- 第 2 章へ: `seed.json` の形は `seed.schema.json`（`categories`・`chapters`・`sources` は任意。それ以外の鍵は拒む）。`definition` の長さの上限は契約では 500、`yomi` の文字の制限は契約に無い（原稿の検査で行う）。
- 第 6 章へ: SQLite は 3 表。対称の関係の正規化（`source < target`）が学習の材料になる。
- 【未確認】`openapi.yaml` を使った自動生成（Schemathesis など）の通り方。HTML の画面の要素の XPath は、実装が無いので手で確かめていない。
