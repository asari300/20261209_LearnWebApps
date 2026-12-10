# 用語集 Wiki の契約（契約の版 1.0.0）

全フレームワークの実装（20 個以上）が従う、用語集 Wiki の契約の正典。ここに無いことは、実装が自由に決めてよい。

- 契約の版は `1.0.0`。`openapi.yaml` の `info.version`、`/healthz` の `contract`、この文書の見出しは同じ値にする（12）。
- 項目の名前は第 2 章の用語のスキーマに揃えてある（[doc/plan/README.md](../../doc/plan/README.md) の 7.1）。契約に入れるのは `slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`・`relations` だけ。
- 契約テスト（Hurl）、実行器 `run.py`、基準実装、`app.toml` の形は第 0 章の 0.4 以降で作る。ここでは決めない。

| ファイル | 中身 |
| --- | --- |
| `README.md` | この文書。契約の正典 |
| `openapi.yaml` | JSON の API（`/healthz`、`/api/terms…`）。OpenAPI 3.2.0。`mise run spec:lint` で検査 |
| `schema.sql` | SQLite のスキーマ（STRICT、外部キー） |
| `seed.schema.json` | `seed.json` の JSON Schema |
| `seed.test.json` | 契約テスト用の固定データ 12 語 |
| `assets/wiki.css` | 最小の CSS（配色の変数だけ） |
| `tools/check_spec.py` | 上のデータの整合の検査（`mise run spec:check`） |

## 1. レベル

| レベル | 中身 | 作る範囲 |
| --- | --- | --- |
| L0 起動 | `GET /healthz`、トップページ、フレームワーク名の表示 | 全フレームワーク |
| L1 読む | 用語の一覧・詳細（関係へのリンク）・検索。HTML と JSON の両方 | 全フレームワーク |
| L2 書く | 用語の作成・更新・削除、入力の検証、CSRF 対策、エラーの表示 | 全フレームワーク |

L3 ログイン、L4 リアルタイム、L5 LLM は、その章のセッションがこの契約に足し、版を上げる（12）。

- L0 は `/healthz` と `/` だけ。L1 は GET だけ。L2 は書き込み・検証・CSRF・エスケープまで。
- エスケープの検査は `definition` で行う。`definition` に `<script>x</script>` を入れて作ると、HTML の画面に `&lt;script&gt;` が出て、`<script>` の要素が出ない。
- 画面と API のどちらも、同じデータを同じ規則で扱う。

## 2. 起動の約束

実装は環境変数を受ける。

| 変数 | 意味 |
| --- | --- |
| `PORT` | 待つポート（必須） |
| `HOST` | 待つアドレス。省略は `127.0.0.1` |
| `WIKI_DB` | SQLite のファイルのパス。無ければ作り、スキーマ（9）を適用する |
| `WIKI_SEED` | 初期データ（10）の JSON のパス。DB の `terms` が空のときだけ読む。無ければ空の DB で始める |

- 起動のコマンド（`start`）は**シェルで実行される**。`$PORT` などの環境変数は、シェルが展開する。シェルスクリプトを書いてもよい。`app.toml` の形そのものは 0.4 で決める。
- 起動から 60 秒以内に `GET /healthz` が 200 を返すこと。
- 外部の CDN に頼らない。画面の CSS は `assets/wiki.css` の写しを各実装が持つ。

## 3. URL

| レベル | HTML | JSON |
| --- | --- | --- |
| L0 | `GET /`（フレームワーク名、検索窓、`/terms` へのリンク） | `GET /healthz` → 200 `{"status":"ok","framework":"<名前>","contract":"1.0.0"}` |
| L1 | `GET /terms?q=&page=`（20 件ずつ）、`GET /terms/{slug}` | `GET /api/terms?q=&limit=&offset=`、`GET /api/terms/{slug}` |
| L2 | `GET /terms/new`、`POST /terms`、`GET /terms/{slug}/edit`、`POST /terms/{slug}`、`POST /terms/{slug}/delete` | `POST /api/terms` → 201 と `Location`、`PUT /api/terms/{slug}` → 200（全置換）、`DELETE /api/terms/{slug}` → 204 |

- `/terms/new` と重なるので、`slug` に `new` は使えない（作ろうとすると `invalid_format`）。
- HTML の `page` は 1 から。1 未満と整数でない値は 422。最後のページより先は、200 で空の一覧にする。
- JSON の `limit` は 1〜100（既定 20）、`offset` は 0 以上（既定 0）。範囲外は 422（`out_of_range`）、整数でない値は 422（`invalid_type`）。

## 4. 用語のデータ

JSON の用語（`GET /api/terms/{slug}`、作成と置き換えの応答）。

```json
{
  "slug": "http-2",
  "ja": "HTTP/2",
  "en": "HTTP/2",
  "yomi": "えいちてぃーてぃーぴーつー",
  "aliases": ["h2"],
  "definition": "1 本の TCP 接続でストリームを多重化する、HTTP の版。",
  "category": "protocol",
  "relations": {
    "broader": [{"slug": "http", "ja": "HTTP"}],
    "narrower": [],
    "related": [],
    "requires": [{"slug": "tcp", "ja": "TCP"}],
    "required_by": [],
    "alternative": [],
    "implements": [],
    "implemented_by": []
  }
}
```

| 項目 | 意味 |
| --- | --- |
| `slug` | 用語の ID。作成のあと変えられない |
| `ja` | 日本語名 |
| `en` | 英語名 |
| `yomi` | `ja` の読み（索引用。文字の種類は問わない） |
| `aliases` | 別名の配列。重複なし。応答では昇順（コードポイントの順） |
| `definition` | 定義 |
| `category` | 分類。11 個のどれか（下） |
| `relations` | 関係（4.1） |

分類（11 個で固定）: `protocol`（プロトコルと通信）、`rendering`（ブラウザと描画）、`data-api`（データと API）、`framework`（言語とフレームワーク）、`security`（セキュリティと認証）、`ui-ux`（UI/UX とアクセシビリティ）、`dev-process`（開発の流れとテスト）、`infrastructure`（サーバ・コンテナ・クラウド）、`hardware`（ハードウェア）、`ai`（LLM とエージェント）、`semantics`（意味とオントロジー）。

### 4.1 関係

保存するのは 5 種だけ。逆向きは保存せず、応答で導く（食い違いを作らないため）。

| 保存する鍵 | 意味 | 応答で出す鍵（この語の側 → 逆向き） |
| --- | --- | --- |
| `broader` | 上位。この語は、挙げた語の一種か一部 | `broader` → `narrower`（下位） |
| `related` | 関連。階層でない連想。**対称** | `related` |
| `requires` | 前提。この語を学ぶ前に知っておく語 | `requires` → `required_by`（この語を前提にする語） |
| `alternative` | 代替。同じ目的に使える別の選択肢。**対称** | `alternative` |
| `implements` | 仕様。この語は、挙げた仕様を実装したもの | `implements` → `implemented_by`（実装） |

- **応答の `relations` は、8 個の鍵をすべて出す**（`broader`・`narrower`・`related`・`requires`・`required_by`・`alternative`・`implements`・`implemented_by`）。空でも `[]`。各要素は `{"slug","ja"}`、配列は `slug` の昇順。
- **要求の `relations` は、保存する 5 個の鍵だけ**で、各配列は slug の文字列。省略した鍵は空。逆向きの鍵（`narrower` など）は未知のフィールドとして無視する。
- 向きのある 3 種（`broader`・`requires`・`implements`）は、要求の `relations.X` が「この語から挙げた語への行」。置き換え（PUT）は、この語から出る行だけを入れ替える。他の語から入ってくる行は変えない。
- 対称の 2 種（`related`・`alternative`）は、相手の側にも同じ関係が現れる。要求の `relations.related` は「この語の相手の全部」で、置き換え（PUT）は、この語を含む組をすべて入れ替える（相手の側から入れた組も消える）。応答の `related` と要求の `related` は、同じ集合を表す。
- 保存（`schema.sql`）では、対称の関係を `source < target`（slug の文字列の順）の 1 行にする。
- 閉路（`broader` の循環など）は、契約では検査しない（第 2 章の原稿の検査が受け持つ）。
- 用語を消すと、その語を含む関係（どちらの向きも）も消える。

## 5. 検索と並び

- `q` は、`slug`・`ja`・`en`・`yomi`・`aliases` の各要素・`definition` のどれかへの**部分一致**。ASCII の英字だけ大文字小文字を区別しない。他の文字は正規化しない（`LIKE` の既定の動きでよい）。
- `%` と `_` は文字として扱う（`LIKE … ESCAPE '\'`）。`q` が省略か空なら全件。
- 一覧の並びは `slug` の昇順（SQLite の既定の BINARY の順）。
- JSON の一覧: `{"items":[…],"total":12,"limit":20,"offset":0}`。`items` の各要素は `slug`・`ja`・`en`・`yomi`・`category`・`definition`（`aliases` と `relations` は持たない）。`total` は `limit` と `offset` を掛ける前の一致数。
- HTML の一覧は 20 件ずつ。ページが前後にあれば、`<a rel="prev">`・`<a rel="next">`（`q` と `page` を保った URL）を出す。

## 6. 書き込みと状態コード

### 6.1 JSON

| 状態 | 意味 |
| --- | --- |
| 200 | 読めた、置き換えた（本文は用語） |
| 201 | 作った（`Location: /api/terms/{slug}`、本文は用語） |
| 204 | 消した |
| 400 | 本文が JSON として読めない、または JSON のオブジェクトでない |
| 404 | その `slug` の用語が無い（PUT・DELETE・GET） |
| 409 | 作成で、既にある `slug`（`errors` に `{"field":"slug","code":"duplicate"}`） |
| 415 | `Content-Type` が `application/json` でない（`charset` などの付加は許す） |
| 422 | 入力の検証の失敗（7）。`limit`・`offset` の範囲外 |

- エラーの本文は RFC 9457（`Content-Type: application/problem+json`）。`{"type":"about:blank","title":…,"status":…}`。`errors`（`[{"field","code"}]`）は 409 と 422 だけ必須。`title` と `detail` の文言は実装が決める。
- `POST /api/terms` と `PUT /api/terms/{slug}` は、`Content-Type: application/json` 以外を 415 にする。L2 の API はログインが無く、これを CSRF の守りとする（HTML のフォームからは JSON を送れない）。
- 作成のあと `slug` は変えられない。PUT の本文の `slug` は無視する（`slug` が無くてもよい）。未知のフィールドは無視する。
- 複数の失敗が重なるときの優先は、404 → 415 → 400 → 422 → 409。409 は、ほかの違反が無いときだけ返す。

要求の例（`POST /api/terms`）と応答は、4 の例と `openapi.yaml` の `example` を見る。

```http
HTTP/1.1 422 Unprocessable Content
Content-Type: application/problem+json

{"type":"about:blank","title":"Validation failed","status":422,
 "errors":[{"field":"slug","code":"invalid_format"},
           {"field":"relations.broader[0]","code":"unknown_term"}]}
```

### 6.2 HTML

| 状態 | 意味 |
| --- | --- |
| 200 | 画面 |
| 303 | 書き込みの成功。作成と更新は `/terms/{slug}` へ、削除は `/terms` へ |
| 403 | CSRF のトークンが無い、または違う（Rails の 422 や Laravel の 419 は 403 に直す） |
| 404 | その `slug` の用語が無い（HTML の画面） |
| 422 | 入力の検証の失敗。入力を残したフォームを再表示する |

- 書き込みのフォームは `application/x-www-form-urlencoded`。優先は 403 → 404 → 422。
- HTML で `slug` が既にあるときは、409 ではなく **422**（`duplicate`）でフォームを再表示する。
- 作成のフォームだけが `slug` の入力を持つ。編集のフォームは `slug` を表示するだけで、入力を持たない（`POST /terms/{slug}` は本文の `slug` を無視する）。

## 7. 入力の検証

実装が行うのは、必須かどうかと長さ、型、形、参照の存在だけ。**第 2 章の書き方の規則（定義の文字数の下限、「。」で終わる、`yomi` の文字の種類など）は契約に持ち込まない。** 長さは Unicode のコードポイントで数える。前後の空白は削らない（保存もそのまま）。

| 項目 | 規則 | コード |
| --- | --- | --- |
| `slug` | 作成だけ。必須、`^[a-z0-9]+(-[a-z0-9]+)*$`、1〜64、`new` 以外。既にあれば重複 | `required`・`invalid_type`・`invalid_format`・`too_long`・`duplicate` |
| `ja` | 必須（空白だけも不可）、1〜100 | `required`・`invalid_type`・`too_long` |
| `en` | 必須（空白だけも不可）、1〜100 | `required`・`invalid_type`・`too_long` |
| `yomi` | 必須（空白だけも不可）、1〜100 | `required`・`invalid_type`・`too_long` |
| `aliases` | 省略は空。文字列の配列、0〜10 個（個数は重複をまとめる前の数）、各 1〜100（空白だけの要素は `required`）。重複は 1 つにまとめる | `invalid_type`・`too_many`・`required`・`too_long` |
| `definition` | 必須（空白だけも不可）、1〜500 | `required`・`invalid_type`・`too_long` |
| `category` | 必須。11 個のどれか | `required`・`invalid_type`・`invalid_value` |
| `relations` | 省略は空。5 個の鍵のそれぞれが slug の配列で、すべて既にある slug。自分自身は不可。同じ slug の重複は 1 つにまとめる | `invalid_type`・`unknown_term`・`self_reference` |

- `required`: 項目が無い、`null`、または（文字列で）空白だけ。型が違えば `invalid_type`。
- `errors[].field` の道筋は、`slug`、`aliases`、`aliases[1]`、`relations`、`relations.broader`、`relations.broader[0]`。HTML でも同じ文字列を使う。
- 範囲外の `limit`・`offset` は `field` が `limit`・`offset`、`code` が `out_of_range`（整数でなければ `invalid_type`）。
- 同じ項目の違反は 1 つ以上出す。契約テストは、違反が 1 つだけの入力で確かめる。
- HTML のフォームは、同じ名前の入力（`slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`）に加えて、関係の 5 つ（`broader`・`related`・`requires`・`alternative`・`implements`）を持つ。`aliases` と関係の 5 つは、**カンマ区切りの 1 行**の入力にする。送られた値は `,` で分け、各要素の前後の空白（ASCII）を削り、空の要素は捨てる。`category` は `<select>`（値は分類の `id`）。

## 8. 画面の要素

契約テストは、次の要素を XPath で見る。見た目は自由。

| 画面 | 必須の要素 |
| --- | --- |
| 全ページ | `<html lang="ja">`、`<footer>` の中の `<span id="fw-name">`（`/healthz` の `framework` と同じ文字列）、外部 CDN なし |
| `/`・一覧 | `<form id="search" method="get" action="/terms">` の `<input type="search" name="q">`、`<ul id="term-list">` の `<li><a href="/terms/{slug}">`、`<p id="total">` に件数の数字、`<a id="new-link" href="/terms/new">`、前後のページの `<a rel="prev">`・`<a rel="next">` |
| 詳細 | `<h1 id="term-ja">`、`<p id="term-en">`、`<p id="term-yomi">`、`<p id="term-category">`（分類の `id`）、`<p id="term-definition">`、`<ul id="term-aliases">`（空でも出す）、関係ごとに `<ul data-rel="broader">` など 8 個（4.1 の鍵。空でも出す。中は `<li><a href="/terms/{slug}">`）、`<a id="edit-link" href="/terms/{slug}/edit">` |
| フォーム | `<form id="term-form" method="post">`、7 の入力、CSRF のトークンは `<input type="hidden" data-csrf name="…" value="…">`（名前はフレームワークのままでよい） |
| 検証の失敗 | `<ul id="errors">` の `<li data-field="slug" data-code="invalid_format">`。入力した値をフォームに残す |
| 削除 | 詳細の `<form id="delete-form" method="post" action="/terms/{slug}/delete">`（CSRF のトークンつき） |

- 値は HTML でエスケープして出す（Markdown や HTML として解釈しない）。
- 最小の CSS は `assets/wiki.css`（配色の変数 `--bg`・`--fg`・`--accent`・`--err` だけ）。各実装が写して持つ。正は、あとで第 15 章に移る。

## 9. SQLite

`schema.sql` が正。STRICT のテーブルが 3 つ。

| 表 | 列 | 備考 |
| --- | --- | --- |
| `terms` | `slug`（主キー）、`ja`、`en`、`yomi`、`definition`、`category` | `category` は 11 個の CHECK |
| `aliases` | `slug`（外部キー、`ON DELETE CASCADE`）、`alias` | 主キーは (`slug`, `alias`)。重複は持たない |
| `relations` | `source`、`type`、`target`（`source`・`target` は外部キー、`ON DELETE CASCADE`） | 主キーは 3 列。`source <> target`。`related` と `alternative` は `source < target` |

- 外部キーは接続ごとの設定。実装は接続のたびに `PRAGMA foreign_keys = ON` を実行する。
- ORM のマイグレーションで同じ構造を作ってよい。契約テストは HTTP だけを見るので、スキーマの同等さは機械では確かめない（第 6 章が比べる）。
- 分類は表にせず CHECK にした。分類の名前（`categories`）は `seed.json` にあるが、Wiki の実装は使わない。

## 10. 初期データ

- 形は `seed.schema.json`。`{"version":1,"categories":[…],"terms":[…],"relations":[{"from","type","to"}]}`（第 2 章の案。`terms` と `relations` を別の配列にする）。`terms` は `slug` の昇順。
- 各語は、契約の 7 個（`slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`）を持つ。`chapters`・`sources`・`categories` は**読み飛ばす**（ダッシュボードが使う）。それ以外の鍵は schema で拒む。
- `relations` は保存する 5 種だけ。`related` と `alternative` は `from < to` の 1 行。
- 読み込みは、全用語を入れてから関係を入れる。読み込みでは検証し直さない（`schema.sql` の制約が最後の守り）。
- `seed.json` 本体は第 2 章が作る（ポータルのビルドの出力）。ここには置かない。
- 契約テストは `seed.json` ではなく、手書きの `seed.test.json`（12 語）を使う。用語集が育っても、試験の期待値が動かないように。語は `http`・`https`・`tcp`・`ip`・`tls`・`dns`・`cookie`・`same-origin-policy`・`cors`・`csrf`・`xss`・`content-security-policy`。分類は 3 種（`protocol`・`security`・`infrastructure`）、関係は 5 種すべて（15 行）を含む。**関係は試験の材料であり、用語の内容として正しいとは限らない**（例: `alternative` と `implements`）。

## 11. 検査

`mise run spec:lint`（`openapi.yaml`）と `mise run spec:check`（`tools/check_spec.py`）が、`mise run check` から呼ばれる。`spec:check` は次を確かめる。

- `seed.test.json` が `seed.schema.json` に合う。
- 関係の先が 12 語の中にある。自分自身を指さない。対称の関係は `from < to`。分類が 11 個のどれか。
- 分類の 11 個が、`schema.sql`・`seed.schema.json`・`openapi.yaml` で同じ。
- `schema.sql` が SQLite で通り、`seed.test.json` を入れて外部キーの違反が 0 件。

## 12. 契約の版

セマンティックバージョニング。

| 上げる | 例 |
| --- | --- |
| 主（2.0.0） | 通っていた実装が落ちる変更。項目や URL の削除、状態コードの変更 |
| 副（1.1.0） | 実装が足せば済む追加。L3〜L5 のエンドポイント、任意の項目、分類の追加 |
| 修正（1.0.1） | 動きを変えない文面の直し。例の誤り |

- 契約を変えるときは、同じコミットで `openapi.yaml` の `info.version`（`Health` の `contract` の値も）とこの文書の見出しを上げ、`seed.test.json` などへの影響を直す。全実装の契約テストをやり直す。
- `spec/wiki/` を変えるセッションは同時に 1 つだけ。順番はスーパーバイザーが決める。

## English summary

`spec/wiki/` is the contract that every implementation of the LearnWebApps glossary wiki follows (version 1.0.0). A term has `slug`, `ja`, `en`, `yomi`, `aliases`, `definition`, `category` (one of 11 fixed ids) and `relations` (five stored kinds: `broader`, `related`, `requires`, `alternative`, `implements`; the inverse kinds `narrower`, `required_by` and `implemented_by` are derived in responses). The contract defines startup (`PORT`, optional `HOST`, `WIKI_DB`, `WIKI_SEED`; the start command runs in a shell), the HTML and JSON URLs for levels L0 to L2, search and ordering, status codes (RFC 9457 problem details for JSON errors), input validation (required and length only), the XPath hooks the contract tests look for, a STRICT SQLite schema, the seed format, and the versioning rule. `openapi.yaml` is OpenAPI 3.2.0 and is checked with `redocly lint`; `tools/check_spec.py` checks the fixture data. Contract tests (Hurl) and the reference implementation come in a later session.
