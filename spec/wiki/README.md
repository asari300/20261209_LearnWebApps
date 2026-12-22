# 用語集 Wiki の契約（契約の版 1.1.1）

全フレームワークの実装（20 個以上）が従う、用語集 Wiki の契約の正典。ここに無いことは、実装が自由に決めてよい。

- 契約の版は `1.1.1`。`openapi.yaml` の `info.version`、`/healthz` の `contract`、この文書の見出しは同じ値にする（12）。
- 項目の名前は第 2 章の用語のスキーマに揃えてある（[doc/plan/README.md](../../doc/plan/README.md) の 7.1）。契約に入れるのは `slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`・`relations` だけ。
- 契約テスト（Hurl）は `tests/`、実行器は `run.py`、基準実装は `src/Python/wiki-stdlib/`（第 0 章の 0.4）。実装のメタ情報 `app.toml` の形は 13。

| ファイル | 中身 |
| --- | --- |
| `README.md` | この文書。契約の正典 |
| `openapi.yaml` | JSON の API（`/healthz`、`/api/terms…`）。OpenAPI 3.2.0。`mise run spec:lint` で検査 |
| `schema.sql` | SQLite のスキーマ（STRICT、外部キー） |
| `seed.schema.json` | `seed.json` の JSON Schema |
| `seed.test.json` | 契約テスト用の固定データ 12 語 |
| `seed.json` | 第 2 章の用語集の全語（ポータルのビルドの出力の写し。手で直さない）。`mise run glossary:seed` で作り直す |
| `assets/wiki.css` | 最小の CSS（配色の変数だけ） |
| `tools/check_spec.py` | 上のデータの整合の検査（`mise run spec:check`） |
| `tests/*.hurl` | 契約テスト（Hurl）。L0〜L2 の 4 ファイル（13） |
| `run.py` | 実装を起動して契約テストを当てる実行器。`mise run wiki:test <dir>`（13） |

## 1. レベル

| レベル | 中身 | 作る範囲 |
| --- | --- | --- |
| L0 起動 | `GET /healthz`、トップページ、フレームワーク名の表示 | 全フレームワーク |
| L1 読む | 用語の一覧・詳細（関係へのリンク）・検索。HTML と JSON の両方 | 全フレームワーク |
| L2 書く | 用語の作成・更新・削除、入力の検証、CSRF 対策、エラーの表示 | 全フレームワーク |

L3 ログイン、L4 リアルタイム、L5 LLM は、その章のセッションがこの契約に足し、版を上げる（12）。

- L0 は `/healthz` と `/` だけ。L1 は GET だけ。L2 は書き込み・検証・CSRF・エスケープまで。
- 書き込みにかかわる画面の要素（`#new-link`・`#edit-link`・`#delete-form` と CSRF のトークン）は L2 のもの。L0・L1 の実装は出さなくてよい（出してもよいが、L0・L1 の契約テストは見ない。飛び先が動くことも約束しない）。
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

- 起動のコマンド（`start`）は**シェルで実行される**。`$PORT` などの環境変数は、シェルが展開する。シェルスクリプトを書いてもよい。`start` を書く `app.toml` の形は 13。
- 起動から 60 秒以内に `GET /healthz` が 200 を返すこと。
- 外部の CDN に頼らない。画面の CSS は `assets/wiki.css` の写しを各実装が持つ。

## 3. URL

| レベル | HTML | JSON |
| --- | --- | --- |
| L0 | `GET /`（フレームワーク名、検索窓、`/terms` へのリンク。`#new-link` は L2 の要素） | `GET /healthz` → 200 `{"status":"ok","framework":"<名前>","contract":"1.1.0"}` |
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

- 応答の用語は、上の 8 項目だけを持つ（余計な項目を出さない）。`relations` は 4.1 の 8 個の鍵だけ。一覧の `items` は 6 項目だけ（5）、`/healthz` は 3 項目だけ。契約テストは項目の数を見る。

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
| 201 | 作った（`Location` は `/api/terms/{slug}`、本文は用語） |
| 204 | 消した |
| 400 | 本文が JSON として読めない、または JSON のオブジェクトでない |
| 404 | その `slug` の用語が無い（PUT・DELETE・GET） |
| 409 | 作成で、既にある `slug`（`errors` に `{"field":"slug","code":"duplicate"}`） |
| 415 | `Content-Type` が `application/json` でない（`charset` などの付加は許す） |
| 422 | 入力の検証の失敗（7）。`limit`・`offset` の範囲外 |

- エラーの本文は RFC 9457（`Content-Type: application/problem+json`）。`{"type":"about:blank","title":…,"status":…}`。`errors`（`[{"field","code"}]`）は 409 と 422 だけ必須。`title` と `detail` の文言は実装が決める。
- 成功の `Location`（JSON の 201、HTML の 303）は、相対（`/api/terms/{slug}`）でも絶対（`http://host/api/terms/{slug}`）でもよい（RFC 9110）。契約テストは、どちらでも通る形で、パスの部分だけを見る。
- `POST /api/terms` と `PUT /api/terms/{slug}` は、`Content-Type: application/json` 以外を 415 にする。L2 の API はログインが無く、これを CSRF の守りとする（HTML のフォームからは JSON を送れない）。
- 作成のあと `slug` は変えられない。PUT の本文の `slug` は無視する（`slug` が無くてもよい）。未知のフィールドは無視する。
- PUT は全置換。本文に `aliases` や `relations`（またはその中の鍵）が無ければ、空に置き換える（今の値を残さない）。HTML の更新フォームも同じで、空の入力は空にする。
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
- CSRF のトークンは、フォームを取った同じクライアント（Cookie を保つ）が送り返す。あるページで取ったトークンは、同じクライアントの別のフォームの POST にも、何度でも使える（1 回で使い捨てにしない。ページごとに別のトークンにしない）。契約テストは、トークンを 1 度取って、続く POST にそのまま使う。
- HTML で `slug` が既にあるときは、409 ではなく **422**（`duplicate`）でフォームを再表示する。
- 作成のフォームだけが `slug` の入力を持つ。編集のフォームは `slug` を表示するだけで、入力を持たない（`POST /terms/{slug}` は本文の `slug` を無視する）。

## 7. 入力の検証

実装が行うのは、必須かどうかと長さ、型、形、参照の存在だけ。**第 2 章の書き方の規則（定義の文字数の下限、「。」で終わる、`yomi` の文字の種類など）は契約に持ち込まない。** 長さは Unicode のコードポイントで数える。前後の空白は削らない（保存もそのまま）。「空白だけ」の判定は、ASCII の空白（半角の空白・タブ・改行）を必ず含む。全角の空白（U+3000）などそれ以外の Unicode の空白を含めるかは、実装の言語の標準の trim に任せる（基準実装は Python の `str.strip()` で、Unicode の空白も含む）。契約テストが見ているのは、半角の空白だけの値だけ。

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

- `required`: 項目が無い、`null`、または（文字列で）空白だけ（`slug` と `category` も同じ）。型が違えば `invalid_type`。
- 任意の項目（`aliases`、`relations`、`relations` の中の各鍵）の `null` は、省略と同じ（空として扱う。エラーにしない）。
- `errors[].field` の道筋は、`slug`、`aliases`、`aliases[1]`、`relations`、`relations.broader`、`relations.broader[0]`。HTML でも同じ文字列を使う。
- 範囲外の `limit`・`offset` は `field` が `limit`・`offset`、`code` が `out_of_range`（整数でなければ `invalid_type`）。
- 同じ項目の違反は 1 つ以上出す。契約テストは、違反が 1 つだけの入力で確かめる。
- HTML のフォームは、同じ名前の入力（`slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`）に加えて、関係の 5 つ（`broader`・`related`・`requires`・`alternative`・`implements`）を持つ。`aliases` と関係の 5 つは、**カンマ区切りの 1 行**の入力にする。送られた値は `,` で分け、各要素の前後の空白（ASCII）を削り、空の要素は捨てる。`category` は `<select>`（値は分類の `id`）。
- 編集のフォームは、今の値を入力欄に入れて出す。`aliases` と関係の 5 つは、昇順の slug や別名を**カンマ区切りの 1 行**にした文字列（`,` の後の空白の有無は自由）。契約テストは、入力欄の値に各要素が含まれること（`contains`）だけを見る。
- 検証に失敗して出し直すフォームは、送られた文字列をそのまま入力欄に戻す（整形しない。`aliases` に `a, b` を送れば `a, b` が戻る）。`<textarea name="definition">` の中身も送られた値そのまま。

## 8. 画面の要素

契約テストは、次の要素を XPath で見る。見た目は自由。

| 画面 | 必須の要素 |
| --- | --- |
| 全ページ | `<html lang="ja">`、`<footer>` の中の `<span id="fw-name">`（`/healthz` の `framework` と同じ文字列）、外部 CDN なし |
| `/`（L0） | `<form id="search" method="get" action="/terms">` の `<input type="search" name="q">`、`/terms` へのリンク（`<a href="/terms">`）。**これだけ**（L0 は DB を要らない。`#term-list`・`#total`・前後のリンクは出さなくてよい） |
| 一覧 `/terms`（L1） | `/` と同じ検索窓（`#search`）に加えて、`<ul id="term-list">` の `<li><a href="/terms/{slug}">`（0 件でも `<ul>` を出す）、`<p id="total">` に件数、前後のページの `<a rel="prev">`・`<a rel="next">`（ページが無ければ出さない） |
| 詳細 | `<h1 id="term-ja">`、`<p id="term-en">`、`<p id="term-yomi">`、`<p id="term-category">`（分類の `id`）、`<p id="term-definition">`、`<ul id="term-aliases">`（空でも出す）、関係ごとに `<ul data-rel="broader">` など 8 個（4.1 の鍵。空でも出す。中は `<li><a href="/terms/{slug}">`） |
| フォーム（L2） | `<form id="term-form" method="post">`、7 の入力、CSRF のトークンは `<input type="hidden" data-csrf name="…" value="…">`（名前はフレームワークのままでよい） |
| 検証の失敗（L2） | `<ul id="errors">` の `<li data-field="slug" data-code="invalid_format">`。入力した値をフォームに残す |
| L2 の要素 | `/` と一覧の `<a id="new-link" href="/terms/new">`。詳細の `<a id="edit-link" href="/terms/{slug}/edit">`。詳細の `<form id="delete-form" method="post" action="/terms/{slug}/delete">`（CSRF のトークンつき） |

- `<p id="total">` は、`limit`・`offset` を掛ける前の一致数の数字を含めばよい（周りの文言は自由。例 `12`、`全 12 件`）。数字は前後が数字でない並びとして現れること（`12` に `112` を含めない）。
- `#term-ja` と `#term-definition` の中身は、値をエスケープしただけにする（前後に空白や改行を足さない。契約テストが、空白を削らずに比べる）。ほかの `#term-*` は、前後の空白を削って比べる。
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
- `seed.json` は第 2 章が作る（ポータルのビルドの出力。`/glossary/seed.json`）。`spec/wiki/seed.json` はその写しで、手で直さない。原稿（`content/glossary/`）を直したら `mise run glossary:seed`（`pnpm glossary:seed`）で作り直してコミットする。写し忘れは、`pnpm test`（`mise run check` の中）が「今の原稿からの出力との一致」で落とす。
- 契約テストは `seed.json` ではなく、手書きの `seed.test.json`（12 語）を使う（`seed.json` を `WIKI_SEED` に渡す起動の確認は `run.py seedtest`、13.2）。用語集が育っても、試験の期待値が動かないように。語は `http`・`https`・`tcp`・`ip`・`tls`・`dns`・`cookie`・`same-origin-policy`・`cors`・`csrf`・`xss`・`content-security-policy`。分類は 3 種（`protocol`・`security`・`infrastructure`）、関係は 5 種すべて（15 行）を含む。**関係は試験の材料であり、用語の内容として正しいとは限らない**（例: `alternative` と `implements`）。

## 11. 検査

`mise run spec:lint`（`openapi.yaml`）と `mise run spec:check`（`tools/check_spec.py`）が、`mise run check` から呼ばれる。`spec:check` は次を確かめる。

- `seed.test.json` が `seed.schema.json` に合う。`seed.json` があれば、この項目と、次の「関係の先」「SQLite」の 2 項目（`seed.test.json` の 12 語の部分は `seed.json` の語数に読み替える）を `seed.json` にもかける。
- 関係の先が 12 語の中にある。自分自身を指さない。対称の関係は `from < to`。分類が 11 個のどれか。
- 分類の 11 個が、`schema.sql`・`seed.schema.json`・`openapi.yaml` で同じ。
- `schema.sql` が SQLite で通り、`seed.test.json` を入れて外部キーの違反が 0 件。
- `assets/wiki.css` と `schema.sql` の写しが、`src/*/*/` の下に同名のファイルがあれば、正と同じ内容（実装のフォルダの写しの取り忘れを見つける）。
- 分類の 11 個の原稿（`content/glossary/categories.json`）が `seed.test.json` の `categories` と同じ（`id`・`ja`・`en`・順）で、`id` が 11 個と一致する。
- 契約の版が、`openapi.yaml` の `info.version`・`Health.contract` の `const`・この文書の見出しで同じ。

## 12. 契約の版

セマンティックバージョニング。

| 上げる | 例 |
| --- | --- |
| 主（2.0.0） | 通っていた実装が落ちる変更。項目や URL の削除、状態コードの変更 |
| 副（1.1.0） | 実装が足せば済む追加。L3〜L5 のエンドポイント、任意の項目、分類の追加。要求をゆるめる変更（通っていた実装は落ちない） |
| 修正（1.0.1） | 動きを変えない文面の直し。例の誤り。契約の文面は変えず、試験を文面に合わせて厳しくする直し（文面どおりの実装は落ちない） |

- 契約を変えるときは、同じコミットで `openapi.yaml` の `info.version`（`Health` の `contract` の値も）とこの文書の見出しを上げ、`seed.test.json` などへの影響を直す。全実装の契約テストをやり直す。
- `spec/wiki/` を変えるセッションは同時に 1 つだけ。順番はスーパーバイザーが決める。

履歴:

- 1.1.1: 契約の文面は変えず、契約テストを文面に追いつかせた（S019）。CSRF のトークンが Cookie に対応すること（Cookie を持たない、または別のクライアントが取ったトークンは 403。6.2）、属性の値の `"` のエスケープ（編集のフォームと 422 の再表示）、上限ちょうどの値の受理（7）、404 が 422 より先であること（6.1・6.2）を試験に足した。トークンを固定値にして Cookie を見ない実装、属性を閉じてしまう実装、上限を 1 厳しくした実装、検証を 404 より先にする実装が通らなくなる。契約の文面どおりの実装は落ちない。
- 1.0.0: 最初の版（S004）。
- 1.1.0: 契約テストの L1 が L2 の要素を要求していた不具合を直した（S014）。`#new-link`・`#edit-link`・`#delete-form`（と CSRF のトークン）を L2 の要素にし、`/` の `#new-link` の必須を L2 に移した。L0・L1 の実装は出さなくてよい（要求をゆるめる。通っていた実装は落ちない）。試験は `l1_read.hurl` から `l2_write.hurl` へ移した。あわせて、`#fw-name`（全ページ）の試験を、編集のフォームと更新の検証の失敗の再表示にも足した。
- 1.0.1: 曖昧だった点を文面で確定（S007。動きは変えない）。`/` と一覧の必須要素の分離、「空白だけ」の範囲、任意の項目の `null`、PUT の全置換、`Location`、`#total`、フォームの初期値と再表示、CSRF のトークンの使い回し、応答の項目の数。

## 13. 実装のフォルダと契約テスト

各実装は自分のフォルダ（例 `src/Python/wiki-stdlib/`）に `app.toml` を置く。アプリのメタ情報の唯一の出どころで、`run.py` と、あとのポータルのビルド（0.5）が読む。この節は文書の追記で、契約の動き（URL・状態コード・検証）は変えない（版は上げない）。

### 13.1 `app.toml`

TOML。下の表の鍵（0.4 の 9 個と、ポータルが足した `summary`）。0.5 以降で他の章が鍵を足してよい（7.2 の要望の表）。`run.py` は知らない鍵を読み飛ばす。

| 鍵 | 必須 | 意味 |
| --- | --- | --- |
| `id` | ○ | 実装の ID。フォルダ名と同じにする（例 `wiki-stdlib`） |
| `name` | ○ | 表示名 |
| `language` | ○ | 言語（例 `Python`） |
| `framework` | ○ | `/healthz` の `framework` と `#fw-name` と同じ文字列。契約テストの変数 `framework` になる |
| `kind` | ○ | `server`・`client`・`static`。契約テストの対象は `server` だけ |
| `start` | ○ | 起動のコマンド。シェルで実行し、cwd は `app.toml` のあるフォルダ。環境変数は 2 |
| `build` | 任意 | 起動の前に 1 度だけ、同じシェル・cwd で実行するコマンド。失敗したら契約テストは落ちる。起動待ちの 60 秒には含めない |
| `level` | 任意 | 狙うレベル（`L0`・`L1`・`L2`）。省略は `L2`。`run.py` はここまで当てる |
| `state` | ○ | `planned`・`wip`・`done`。`run.py` は見ない（ポータルが使う） |
| `summary` | 任意 | ポータルのカードに出す短い概要。`run.py` は見ない |

```toml
id = "wiki-stdlib"
name = "Python 標準ライブラリ（基準実装）"
language = "Python"
framework = "python-stdlib"
kind = "server"
start = "python3 -I app.py"
level = "L2"
state = "done"
```

### 13.2 `run.py`

標準ライブラリだけの Python（3.11 以降）。`python3 -I spec/wiki/run.py …` か `mise run wiki:test <dir>`。

| 命令 | 動き |
| --- | --- |
| `test <dir>` | `<dir>/app.toml` を読む。空きポートと一時ディレクトリの `WIKI_DB`（毎回新しい DB）を用意し、`WIKI_SEED` に `seed.test.json` を渡す。`build` があれば実行し、`start` をシェルで新しいプロセスグループとして起動する。`/healthz` を 0.5 秒ごとに最大 60 秒待つ。L0 → L1 → L2 の順に（`level` まで）`hurl --test` を当て、落ちたらそこで止める。最後にプロセスグループごと SIGTERM し、5 秒待って残っていれば SIGKILL する。達したレベルを `<id>: reached L2 (target L2)` の形で出す |
| `seedtest <dir>` | `test` と同じに起動するが、`WIKI_SEED` に `seed.json` を渡し、Hurl は当てない。`/healthz` が 200 で、`/api/terms` の `total` が `seed.json` の語数と一致すれば 0。`mise run wiki:seedtest <dir>`（`mise run check` は基準実装に対して行う） |
| `selftest` | Python で書いた検索と関係の導出のモデルを `seed.test.json` に当て、`tests/l1_read.hurl` の期待値（検索の件数と並び、関係の件数と slug）と照合する。契約テストの期待値の書き間違いを、実装なしで見つける |

終了コード: 0 は狙うレベルまで通った。1 は落ちた（起動しない、60 秒で `/healthz` が返らない、Hurl が落ちた、`build` が失敗）。2 は使い方か `app.toml` の誤り、`hurl` が無い、`kind` が `server` でない。サーバの出力は一時ファイルに取り、落ちたときだけ末尾を出す。

### 13.3 契約テスト（`tests/`）

| ファイル | 中身 |
| --- | --- |
| `l0_health.hurl` | `/healthz` の 3 項目、`/` の必須要素、`#fw-name` |
| `l1_read.hurl` | 一覧（件数・並び・`limit`・`offset`）、検索、詳細の 8 個の鍵と逆向きの導出、`aliases` の昇順、404、HTML の一覧と詳細 |
| `l2_write.hurl` | JSON の作成・置き換え・削除、対称関係の置き換え、上限ちょうどの値、HTML のフォーム（作成・編集・削除）、エスケープ（本文と属性）、ページ送り |
| `l2_errors.hurl` | JSON の 400・404・409・415・422（項目とコードごと）、HTML の 403（Cookie に対応しないトークンを含む）・404・422（属性のエスケープを含む）、404 → 422 の優先 |

- 変数は `base`（`http://127.0.0.1:<port>`）、`base_alt`（`http://localhost:<port>`。同じサーバへ向かう別のクライアントの代わり。Cookie は host ごとなので、`base` の Cookie は送られない）、`framework`。
- 前提は、`seed.test.json` の 12 語だけが入った新しい DB。L1 は読むだけ。L2 は作った語（`x-` と `zz-` で始まる slug）を自分で消し、seed の語は変えない（`l2_errors.hurl` の終わりで、語が 12 語のまま変わっていないことを確かめる）。
- CSRF のトークンの名前は実装によるので、`xpath "string(//input[@data-csrf]/@name)"` で取り出して `[Form]` に使う。作成と更新の成功の `Location` は、相対でも絶対でも通す（RFC 9110 が許す）。
- Hurl の癖: `[Form]` の値は `#` から先がコメントになる。配列は直接比べられないので `[i].slug` を 1 つずつ書く（`run.py selftest` はこの書き方を読む）。単一の一致のフィルタ式（`$.errors[?(...)]`）は `exists` で確かめる。
- Hurl は `mise.toml` で 8.1.0 に固定している。配布のバイナリは `libxml2.so.2` を要する。Ubuntu 26.04 のように `libxml2.so.16` しか無い環境では動かないので、その環境の人が自分で用意する（CI の ubuntu-24.04 は動く）。

## English summary

`spec/wiki/` is the contract that every implementation of the LearnWebApps glossary wiki follows (version 1.1.1). A term has `slug`, `ja`, `en`, `yomi`, `aliases`, `definition`, `category` (one of 11 fixed ids) and `relations` (five stored kinds: `broader`, `related`, `requires`, `alternative`, `implements`; the inverse kinds `narrower`, `required_by` and `implemented_by` are derived in responses). The contract defines startup (`PORT`, optional `HOST`, `WIKI_DB`, `WIKI_SEED`; the start command runs in a shell), the HTML and JSON URLs for levels L0 to L2, search and ordering, status codes (RFC 9457 problem details for JSON errors), input validation (required and length only), the XPath hooks the contract tests look for, a STRICT SQLite schema, the seed format (`seed.json` is a committed copy of the glossary portal's build output, regenerated with `mise run glossary:seed`), and the versioning rule. `openapi.yaml` is OpenAPI 3.2.0 and is checked with `redocly lint`; `tools/check_spec.py` checks the fixture data. Section 13 defines the per-implementation `app.toml`, the runner `run.py` (`test <dir>` starts an implementation on a free port with a fresh SQLite file and runs the Hurl tests in `tests/` level by level; `seedtest <dir>` starts it with `seed.json` and checks that `/api/terms` reports every term; `selftest` checks the expected values in the tests against a small Python model), and the contract tests themselves. The reference implementation is `src/Python/wiki-stdlib/` (standard library only).
