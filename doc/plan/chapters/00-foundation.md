# 第 0 章 基盤と共通お題 — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: なし（第 1・2・17 章と第 7〜12 章がこの章に依存する）
- 見積もり: 節 5 個、セッション 5 回（うち 1 回は横展開が始まってから）

## 1. ねらい

- モノレポで、言語ごとに独立したプロジェクトを並べる理由と、worktree で並行に作業する運用が分かる。
- ツールの版を mise・uv・pnpm・cargo で分担して固定し、ロックファイルで再現する方法が分かる。
- 契約（OpenAPI・SQLite のスキーマ・試験データ・契約テスト）を先に決め、複数の実装を同じ物差しで測る開発が分かる。
- フレームワークを使わない基準実装（Python の標準ライブラリだけ）で、L0〜L2 の要求が HTTP の上で何をしているかが分かる。
- 差分だけを検査する CI の考え方（変更から影響範囲を求める）が分かる。

## 2. 範囲

- やること: CLAUDE.md、スキル 2 個、mise.toml、雛形の整理、共通お題の契約（`spec/wiki/`）、契約テスト（Hurl）と実行器、基準実装 `src/Python/wiki-stdlib/`、サムネイルとメタ情報の書き出し、CI の判定スクリプトと workflow の案。
- やらないこと: ポータルの画面（第 1 章）、用語ファイルのスキーマと関係の語彙の確定（第 2 章。この章は仮の形で受ける）、共通の見た目の作り込み（第 15 章）、L3〜L5、GitHub Actions の有効化（ユーザーの判断）、セッション記録のフック・スライド・監査役のレビュー（13 で扱う）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 0.1 規約とモノレポ | `CLAUDE.md`、`.claude/skills/{start-session,finish-session}/SKILL.md`、`log/work/_TEMPLATE.md`、雛形の整理 | モノレポの構成、worktree、作業記録 | git、Claude Code のスキル |
| 0.2 版の固定 | `mise.toml`・`mise.lock`、根の `pyproject.toml`・`uv.lock`、`.markdownlint-cli2.jsonc`、`mise run check` | ツールとロックファイルの分担 | mise 2026.12.6（手元 2026.10.13）、uv 0.13.13、Python 3.15.2、Node 26.15.0 LTS、pnpm 12.28.0、markdownlint-cli2 0.24.2 |
| 0.3 共通お題の契約 | `spec/wiki/{README.md,openapi.yaml,schema.sql,seed.schema.json,seed.test.json,assets/wiki.css}` と、整合の検査 `spec/wiki/tools/check_spec.py`（`build_seed.py` は作らない。README 7.1） | OpenAPI、RFC 9457、SQLite の STRICT テーブル | OpenAPI 3.2.1、@redocly/cli 2.88.0、SQLite 3.53.4 |
| 0.4 契約テストと基準実装 | `spec/wiki/tests/*.hurl`、`spec/wiki/run.py`、`src/Python/wiki-stdlib/` | 契約テスト、CSRF、PRG、LIKE のエスケープ | Hurl 8.1.0、Python 標準の `wsgiref`・`sqlite3` |
| 0.5 サムネイル・メタ情報・CI | `mise run portal:thumbs`（第 1 章の `shoot.py`）、`.github/scripts/ci_plan.py`、`.github/workflows/ci.yml`（main への push と手動起動）、`content/chapters/00-foundation/`（3.3） | ヘッドレスブラウザ、差分検査 | Playwright（PyPI）1.65.3 |

### 3.1 規約（0.1）

CLAUDE.md の章立て。GlobeMode の 7 章から、Rust の crate・MSL・Rumoca・スライド・伏せ字の記録・監査役のレビューを削り、教材向けの 3 つ（契約・原稿・クラウドの線）を足す。

1. 作業は worktree で行う（`feature/sNNN-<topic>`、`.git-worktree/sNNN-<topic>`、`mise trust && mise install --locked`、`.venv` を共有しない）
2. ディレクトリの意味（README 2.3 の表に「編集してよいか」の列を付ける。`spec/wiki/` は第 0 章のセッションだけが変える）
3. ツールの分担（下の 3.2）
4. 共通お題の契約（`spec/wiki/README.md` へのリンク。契約を変えたら `info.version` を上げ、全実装の `wiki:test` をやり直す）
5. 教材の書き方（`content/` の置き場、カードの記法、出典と確認日、【未確認】、markdownlint）
6. エージェントがしないこと（クラウド・sudo・Windows 側・実機・課金。手順書だけ書く）
7. 締めのチェックリスト（`/finish-session`）

雛形の扱い: `src/20261209_learnwebappframework/` と `[project.scripts]` を消し、根の `pyproject.toml` を道具用の非パッケージ（`[tool.uv] package = false`、名前 `learnwebapps-tools`、dev 依存に `playwright`）にする。各 Python の実装は `src/Python/wiki-*/` に独立した `pyproject.toml` と `uv.lock` を持つ（uv workspace にしない。Django と Flask などの依存が 1 つの lock でぶつからないように）。README.md は英語の要約を数行書く。

スキル: start-session は GlobeMode の 61 行から「worktree を作る → `mise trust` → `mise install --locked` → 作業記録を `_TEMPLATE.md` から作る」に絞る。finish-session は「`mise run check` → 触った実装の `mise run wiki:test <dir>` → 作業記録を数字で仕上げる → ステージした差分にホームのパス・メールアドレスが 0 件 → feature ブランチにコミット」までにし、main へのマージと push はユーザーの決定を待つ（13 の問 1）。

作業記録 `log/work/<YYYY-MM-DD>-sNNN-<topic>.md` の書式は GlobeMode の作業記録の雛形から「Phase」「セッション文書」「セッション記録」を削り、「章と節」「完了の定義の結果」（11 の各条件を ○・×・対象外で書く表）を足す。

### 3.2 mise とほかの道具の分担（0.2）

| 道具 | 受け持つもの | ロック |
| --- | --- | --- |
| mise | 言語とツールの版、タスク | `mise.lock`（`[settings] lockfile = true`） |
| uv | Python 本体（`.python-version` は `3.15`）と Python の依存 | 根と各実装の `uv.lock` |
| pnpm | JS/TS の依存。実装ごとに独立（pnpm workspace にしない） | 各実装の `pnpm-lock.yaml` |
| cargo・go・mix・bundle・composer | 各言語の依存 | 各実装のロック |

- 最初の `[tools]` は `uv`、`node = "26"`、`pnpm`、`hurl`、`"npm:markdownlint-cli2"`、`"npm:@redocly/cli"` だけ。rust・go・ruby・elixir・php などは、その章の最初のセッションで足す。Python は mise に入れない。
- `[env]` に `CARGO_BUILD_JOBS = "2"` を最初から置く。共有の `CARGO_TARGET_DIR`（main の `.git-worktree/target-shared`）は第 9 章で足す。
- タスクの名前は `<対象>:<動詞>`。引数は `usage` で受ける（`arg()` は非推奨）。

| タスク | 中身 | 作る節 |
| --- | --- | --- |
| `check` | `md:lint`、`spec:lint`、`spec:check`、`python3 -I spec/wiki/run.py selftest`、`uv sync --locked` | 0.2（後の節で行を足す） |
| `md:lint` | `markdownlint-cli2 "**/*.md" "#**/node_modules" "#.git-worktree"` | 0.2 |
| `spec:lint` | `redocly lint spec/wiki/openapi.yaml` | 0.3 |
| `spec:check` | `uv run --locked python -I spec/wiki/tools/check_spec.py`（`seed.test.json`・`schema.sql`・分類の整合）。`spec:seed` は作らない（`seed.json` は第 2 章が作る） | 0.3 |
| `wiki:test <dir>` | `python3 -I spec/wiki/run.py test <dir>` | 0.4 |
| `ci:plan [base]` | `python3 -I .github/scripts/ci_plan.py <base>` | 0.5 |

### 3.3 0.5 の実態と判断（S041、2026-12-23）

このプランのあとに第 1 章が先に作ったものがあるので、0.5 の 4 つは次のとおりにした。

| プランの案 | 判断 | 理由 |
| --- | --- | --- |
| `run.py thumb` | 作らない（足りている） | `shoot.py`（`mise run portal:thumbs`）が `run.py` の起動と停止を使って撮る。置き場は `src/Astro/portal/src/assets/thumbs/`、撮るのは `/` |
| `run.py index`（`apps.json`、結果の JSON） | 作らない（要らない） | ポータルが `app.toml` をビルドのときに直接読んで検査する。レベルの到達は `check` が落ちるかどうかで分かる |
| `.github/scripts/ci_plan.py` | 作った（足りなかった） | 手元で回す検査を選ぶ。`--base`・`--head` は作らず、引数は比べる相手 1 つ |
| 手動起動の CI | 足りていた | `ci.yml` は main への push でも回る（README 7.7）。アクションの SHA の固定だけ足した。CI では絞らない |

理由の詳しい説明と、ジョブを分ける設計は [0.5 の解説](../../../content/chapters/00-foundation/0-5-thumb-meta-ci.md)。`wiki:all` も作らない（`check` が実装を順に並べている）。README 7.2 の「撮るスクリプトは `run.py thumb`」は、この判断より古い。

## 4. 共通お題との関係

この章が契約の持ち主。正典は `spec/wiki/README.md`（下の要約を詳しくしたもの）と `openapi.yaml`。契約の版は `1.0.0` から始める。

**4 章の項目名は古い。S004 で作った `spec/wiki/README.md` が、README 7.1 に揃えた名前（`ja`・`en`・`yomi`・`definition`・`category`・`relations` の 5 種。`body`・`specs` は無い）で書き直したもの。食い違いは `spec/wiki/README.md` を正とする。**

### 4.1 起動の約束と URL

実装は環境変数 `PORT`（`127.0.0.1` で待つ）、`WIKI_DB`（SQLite のパス。無ければ作る）、`WIKI_SEED`（JSON のパス。DB の `terms` が空のときだけ読む）を受ける。

| レベル | HTML | JSON |
| --- | --- | --- |
| L0 | `GET /`（フレームワーク名、検索窓、`/terms` へのリンク） | `GET /healthz` → 200 `{"status":"ok","framework":"<名前>","contract":"1.1.0"}` |
| L1 | `GET /terms?q=&page=`（20 件ずつ）、`GET /terms/{slug}` | `GET /api/terms?q=&limit=&offset=`、`GET /api/terms/{slug}` |
| L2 | `GET /terms/new`、`POST /terms`、`GET /terms/{slug}/edit`、`POST /terms/{slug}`、`POST /terms/{slug}/delete` | `POST /api/terms` → 201＋`Location`、`PUT /api/terms/{slug}` → 200（全置換）、`DELETE /api/terms/{slug}` → 204 |

- 検索は `slug`・`title`・`reading`・`aliases`・`summary` の部分一致（ASCII だけ大文字小文字を区別しない。`body` は対象外）。`%` と `_` は文字として扱う（`LIKE … ESCAPE '\'`）。並びは `slug` の昇順。`limit` は既定 20・上限 100、範囲外は 422。
- 関係は `broader`・`related`・`prerequisite`・`alternative` を保存する。`narrower` は `broader` の逆から求める。`related` と `alternative` は双方向（保存した向きと逆向きの和）。各リストは `slug` の昇順。
- HTML の書き込みは成功で 303（作成・更新は `/terms/{slug}`、削除は `/terms`）、検証の失敗で 422（入力を残したフォームを再表示）、CSRF のトークンが無い・違うときは 403（Rails の 422 や Laravel の 419 は 403 に直す）。
- JSON の書き込みは `Content-Type: application/json` 以外を 415 にする（L2 の API はログインが無く、これを CSRF の守りとする）。`slug` は作成のあと変えられない（PUT の本文の `slug` は無視する）。未知のフィールドは無視する。

### 4.2 要求と応答の例

```http
POST /api/terms HTTP/1.1
Content-Type: application/json

{"slug":"http-2","title":"HTTP/2","reading":"エイチティーティーピーツー","aliases":["h2"],
 "summary":"1 本の TCP 接続でストリームを多重化する HTTP の版。","body":"",
 "specs":["https://www.rfc-editor.org/rfc/rfc9113"],
 "relations":{"broader":["http"],"related":[],"prerequisite":["tcp"],"alternative":[]}}

HTTP/1.1 201 Created
Location: /api/terms/http-2
Content-Type: application/json

{"slug":"http-2","title":"HTTP/2", …入力と同じ…,
 "relations":{"broader":[{"slug":"http","title":"HTTP"}],"narrower":[],"related":[],
              "prerequisite":[{"slug":"tcp","title":"TCP"}],"alternative":[]},
 "updated_at":"2026-12-09T12:00:00Z"}
```

```http
HTTP/1.1 422 Unprocessable Content
Content-Type: application/problem+json

{"type":"about:blank","title":"Validation failed","status":422,
 "errors":[{"field":"slug","code":"invalid_format"},
           {"field":"relations.broader[0]","code":"unknown_term"}]}
```

一覧は `{"items":[{"slug","title","reading","summary"}],"total":12,"limit":20,"offset":0}`。エラーはすべて RFC 9457 の形（`errors` は 422 だけ必須）。状態は 400 `malformed_json`、404、409 `duplicate`（既にある slug）、415、422。

### 4.3 入力の検証

| フィールド | 規則（長さは Unicode のコードポイントで数える。前後の空白は削らない） | コード |
| --- | --- | --- |
| `slug` | 必須、`^[a-z0-9]+(-[a-z0-9]+)*$`、1〜64 | `required`・`invalid_format`・`too_long`・`duplicate` |
| `title` | 必須（空白だけも不可）、1〜100 | `required`・`too_long` |
| `reading` | 任意、0〜100 | `too_long` |
| `aliases` | 文字列の配列、0〜10 個、各 1〜100 | `invalid_type`・`too_many`・`too_long` |
| `summary` | 必須、1〜200 | `required`・`too_long` |
| `body` | 任意、0〜20000。HTML ではエスケープしたテキストとして出す（Markdown を描かない） | `too_long` |
| `specs` | `https://` で始まる URL の配列、0〜5 個 | `invalid_format`・`too_many` |
| `relations.*` | 既にある slug の配列。自分自身は不可 | `unknown_term`・`self_reference` |

HTML のフォームは同じ名前の入力を持ち、`aliases`・`specs`・関係の 4 つはカンマ区切りの 1 行にする。型が違う値は `invalid_type`。

### 4.4 画面の要素（契約テストが XPath で見る所）

| 画面 | 必須の要素 |
| --- | --- |
| 全ページ | `<html lang="ja">`、`<footer>` の中の `<span id="fw-name">`（`/healthz` の `framework` と同じ文字列）、外部 CDN なし |
| `/`・一覧 | `<form id="search" method="get" action="/terms">` の `<input type="search" name="q">`、`<ul id="term-list">` の `<li><a href="/terms/{slug}">`、`<p id="total">` に件数の数字 |
| 詳細 | `<h1 id="term-title">`、`<p id="term-summary">`、`<div id="term-body">`、関係ごとに `<ul data-rel="broader">` など 5 個（空でも出す） |
| フォーム | `<form id="term-form" method="post">`、CSRF のトークンは `<input type="hidden" data-csrf name="…" value="…">`（名前はフレームワークのままでよい） |
| 検証の失敗 | `<ul id="errors">` の `<li data-field="slug" data-code="invalid_format">` |
| 削除 | `<form id="delete-form" method="post" action="/terms/{slug}/delete">` |

書き込みにかかわる要素（`#new-link`・`#edit-link`・`#delete-form`、CSRF のトークン）は L2 だけ（契約 1.1.0。L0・L1 の実装は出さなくてよい）。

最小の CSS は `spec/wiki/assets/wiki.css`（配色の変数 `--bg`・`--fg`・`--accent`・`--err` だけ）を各実装が写して持つ。正は第 15 章に移す。

### 4.5 SQLite のスキーマ（`spec/wiki/schema.sql`）

```sql
PRAGMA foreign_keys = ON;
CREATE TABLE terms (
  slug TEXT PRIMARY KEY, title TEXT NOT NULL, reading TEXT NOT NULL DEFAULT '',
  summary TEXT NOT NULL, body TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL
) STRICT;
CREATE TABLE aliases (slug TEXT NOT NULL REFERENCES terms ON DELETE CASCADE, alias TEXT NOT NULL,
  PRIMARY KEY (slug, alias)) STRICT;
CREATE TABLE specs (slug TEXT NOT NULL REFERENCES terms ON DELETE CASCADE, url TEXT NOT NULL,
  PRIMARY KEY (slug, url)) STRICT;
CREATE TABLE relations (
  source TEXT NOT NULL REFERENCES terms ON DELETE CASCADE,
  type TEXT NOT NULL CHECK (type IN ('broader','related','prerequisite','alternative')),
  target TEXT NOT NULL REFERENCES terms ON DELETE CASCADE,
  PRIMARY KEY (source, type, target), CHECK (source <> target)) STRICT;
```

ORM のマイグレーションで同じものを作ってよい。契約テストは HTTP だけを見るので、スキーマの同等さは機械では確かめない（第 6 章が比べる）。

### 4.6 `seed.json` と L0〜L2 の線引き

- 形: `{"version":1,"terms":[{slug,title,reading,aliases,summary,body,specs,relations:{broader,related,prerequisite,alternative}}]}`（`slug` の昇順、JSON Schema は `seed.schema.json`）。読み込みは全用語を入れてから関係を入れる。
- `seed.json` は `build_seed.py` が `content/glossary/*.md` の frontmatter から作る（形の確定は第 2 章。それまでは frontmatter の名前を上の JSON のキーと同じと仮定する）。
- 契約テストは `seed.json` を使わず、手書きの固定データ `seed.test.json`（12 語: `http`・`https`・`tcp`・`ip`・`tls`・`dns`・`cookie`・`same-origin-policy`・`cors`・`csrf`・`xss`・`content-security-policy`）を使う。用語集が育っても試験の期待値が動かないように。
- L0 は `/healthz` と `/` だけ、L1 は GET だけ、L2 は書き込み・検証・CSRF・エスケープ（`body` に `<script>x</script>` を入れて HTML に `&lt;script&gt;` が出る）まで。

### 4.7 契約テスト（Hurl）

Hurl を採る。1 つの実行ファイルで言語を問わず、HTML を XPath で、JSON を JSONPath で確かめられ、CSRF のトークンを `xpath` で取って `urlEncode` で本文に埋められる。Playwright は JS の実行が要る検査が出たら第 17 章で足す。Schemathesis（OpenAPI からの自動生成）は第 17 章の演習に回す。

- ファイル: `spec/wiki/tests/{l0_health,l1_read,l2_write,l2_errors}.hurl`。変数は `base` と `framework`。
- `run.py test <dir>`: `<dir>/app.toml` を読み、空きポートと一時ディレクトリの `WIKI_DB` を用意して `start` を新しいプロセスグループで起動し、`/healthz` を 0.5 秒ごとに最大 60 秒待ち、L0 → L1 → L2 の順に `hurl --test --variable base=… --variable framework=…` を回し、最後にプロセスグループごと SIGTERM（5 秒後に SIGKILL）する。結果は `spec/wiki/results/<id>.json`（`{"id","level":"L2","checked_at","hurl":"8.1.0"}`、通った最高のレベル）。**（S005 の状況: 0.4 は達したレベルの表示と終了コードまで。この JSON の書き出しは 0.5 の `index` と一緒に作る。）**
- `run.py selftest`: Python で検索と関係の導出の規則を `seed.test.json` に当て、Hurl の期待値（件数）と一致するかを確かめる。

## 5. ポータルへの載せ方

ポータルの `showcase` コレクションが、各実装の `app.toml`（手書き）をビルドのときに直接読む（`apps.json` は作らない。3.3）。

```toml
id = "wiki-stdlib"
title = "Python 標準ライブラリ"
summary = "フレームワークを使わず wsgiref と sqlite3 だけで契約を満たす基準実装。"
tags = ["python", "mpa", "reference"]
state = "done"            # planned | wip | done
chapter = 0
[run]
setup = ""                # 任意。例 "uv sync --locked"
start = "python3 -I app.py"
```

- **S005 で決めた `app.toml` の形は [spec/wiki/README.md](../../../spec/wiki/README.md) の 13 が正（上の例の `title`・`summary`・`tags`・`chapter`・`[run]` は古い案）。**
- サムネイル: `mise run portal:thumbs` が各実装を起動し、`/` を 1280×800・倍率 0.5 で PNG に撮り、`src/Astro/portal/src/assets/thumbs/<id>.png`（640×400）に置く。コミットする。CI では撮らない。
- カード: 「基盤と共通お題」（概要「全フレームワークが従う用語集 Wiki の契約と、それを確かめる契約テストの仕組み」、サムネイルは契約の一覧表）と「wiki-stdlib」。
- 島の案: 実装 × L0〜L2 の達成の表（第 1 章が作る。結果の JSON が要ると分かったら足す）。

## 6. 用語の候補

`monorepo`（モノレポ）、`git-worktree`、`toolchain-pinning`（ツールの版の固定）、`lockfile`（ロックファイル）、`semantic-versioning`、`mise`、`uv`、`pnpm`、`openapi`、`json-schema`、`contract-testing`（契約テスト）、`reference-implementation`（基準実装）、`problem-details`（RFC 9457）、`http-status-code`、`http-303`、`http-415`、`http-422`、`post-redirect-get`、`csrf-token`、`html-escaping`、`sqlite`、`strict-table`、`foreign-key`、`seed-data`（初期データ）、`like-escape`、`hurl`、`xpath`、`jsonpath`、`headless-browser`、`incremental-ci`（差分検査）、`wsgi`、`process-group`。

関係の例: `http-303` broader `http-status-code`／`post-redirect-get` prerequisite `http-303`／`csrf-token` related `csrf`／`hurl` alternative `playwright`／`strict-table` broader `sqlite`。

## 7. Anki のカードの例

目標 30 枚（穴埋め 20、穴埋め選択 10）。

```yaml
- id: Z-F00-001
  text: HTTP API のエラーを JSON で返す標準の形は RFC [[9457]] の Problem Details である。
- id: Z-F00-002
  text: フォームの送信が成功したあと 303 で GET に移す設計を [[PRG]] パターンという。
- id: Z-F00-003
  text: SQLite でテーブルの宣言に [[STRICT]] を付けると、列の型に合わない値を拒む。
- id: S-F00-001
  question: 送られた本文の Content-Type をサーバが受け付けないときの状態コードは[[]]である。
  choices: ["415", "400", "406", "422"]
  answer: 1
- id: S-F00-002
  question: mise.toml で解決した正確な版を記録するファイルは[[]]である。
  choices: ["mise.lock", ".tool-versions", "uv.lock", "mise.local.toml"]
  answer: 1
```

## 8. 小演習の案

1. `wiki-stdlib` の CSRF の検査を消し、`mise run wiki:test` の L2 だけが落ちることを確かめてから戻す。
2. `l1_read.hurl` に「`q=%` で 0 件」の検査を足し、LIKE のエスケープを外すと落ちることを確かめる。
3. `seed.test.json` の `https` に `broader: ["http"]` を足し、`/api/terms/http` の `narrower` に出ることと、`selftest` の期待値の直し方を確かめる。
4. mise に `wiki:open <dir>`（起動してブラウザの URL を表示するだけ）のタスクを足す。
5. `GET /api/terms` に `X-Total-Count` の応答ヘッダを足し、OpenAPI に書いて `spec:lint` を通す。

## 9. 前提と環境

- エージェントができること: mise・uv・pnpm での導入（`mise install`、`uv sync`、`uv run playwright install chromium`）、ファイルの作成、手元でのテスト、コミット。
- ユーザーが行うこと: Chromium の OS 依存ライブラリが足りないときの `sudo uv run playwright install-deps chromium`、GitHub Actions を有効にするかどうかと main への push、mise 本体の更新（手元は 2026.10.13、現行は 2026.12.6）。
- RAM 7 GB: 実装は同時に 1 個だけ起動する（`wiki:all` も順番）。Chromium は撮影のあいだだけ起動し、1 タブにする。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `foundation-rules` | 0.1・0.2 | 最初に単独 |
| 2 | `wiki-contract` | 0.3 | 第 2 章の用語スキーマの相談と並行できる |
| 3 | `wiki-reference-stdlib` | 0.4 | 2 のあと。第 1 章と並行できる |
| 4 | （`astro-portal-gallery`） | 0.5 の前半 | サムネイルは第 1 章の 1.3 で作った |
| 5 | `foundation-index-ci`（S041） | 0.5 の後半 | 実装 3 個の時点で行った |

## 11. 完了の定義

- 0.1: `CLAUDE.md` とスキル 2 個がある。`src/20261209_learnwebappframework/` が無い。`uv sync --locked` が通る。
- 0.2: 新しい worktree で `mise trust && mise install --locked && mise run check` が終了コード 0。`mise.lock` がコミットされている。
- 0.3: `mise run spec:lint` の error 0。`seed.test.json` が `seed.schema.json` に合う。`sqlite3 :memory: < spec/wiki/schema.sql` が通る。
- 0.4: `mise run wiki:test src/Python/wiki-stdlib` が L2 を出す。`run.py selftest` が通る。終了後に `PORT` で待つプロセスが残らない（`ss -ltn` で確認）。
- 0.5: `portal:thumbs` の PNG が 640×400。ポータルに全 `app.toml` が載る（`portal:check`）。`test_ci_plan.py` が通り、`spec/wiki/` の変更で全部、`src/Python/wiki-stdlib/` だけの変更でその実装の検査を選ぶ。
- 全節: `mise run md:lint` の警告 0。作業記録の「完了の定義の結果」がすべて ○ か対象外。

## 12. 他章との分担と依頼

- 第 1 章へ: `app.toml` と `src/assets/thumbs/` を読んでカードと達成表を作る（1.3 で実装済み）。
- 第 2 章へ: frontmatter のキー名を 4.6 の JSON のキーに合わせるか、違えるなら対応表を `build_seed.py` 用に示してほしい。関係の語彙に「仕様」があるが、契約では URL の配列 `specs` として扱う。
- 第 6 章へ: `schema.sql` と `openapi.yaml` を解説の題材にしてほしい（変更は第 0 章を通す）。
- 第 7〜12 章へ: 各実装は `app.toml` を置き、`mise run wiki:test <dir>` の L2 を完了条件にする。CSRF の失敗を 403 に、検証の失敗を 422 と `#errors` に合わせる。
- 第 15 章へ: `wiki.css` の配色の変数の正を引き取ってほしい。第 17 章へ: Hurl と CI の解説、Schemathesis の演習を任せる。

## 13. リスクと未決事項

- HTML の XPath の約束（`id`・`data-*`）が、フレームワークの雛形と合わず手間になる実装がある（Django の admin 風、Phoenix の LiveView のフォーム）。L2 を通せない実装は、`app.toml` の `state` を `wip` にして理由を残す。
- Python 3.15 は出て間もなく、Django などの依存に 3.15 用の wheel が無いことがある。その実装だけ `.python-version` を 3.14 に下げてよいとする。
- GlobeMode の重い仕組みは今は入れない: セッションごとのスライド（解説はポータルの章ページが担う）、監査役のレビュー（契約テストが客観の検査になる）、伏せ字のセッション記録（作業記録で足りる。要るなら GlobeMode のセッション記録のフックと試験を写すだけで 1 セッション）。
- ユーザーに聞くこと:
  1. CI は GitHub Actions で回すか。回すなら GlobeMode と同じく main へ直接 push か、PR か。
  2. セッション記録（伏せ字にした全量のログ）を残すか。
  3. サムネイルの PNG をコミットしてよいか（全実装で 30 枚、1 枚 50 KB 前後の見込み【未確認】）。

## 14. 出典

- （確認日はすべて 2026-12-09）mise 2026.12.6（2026-12-09 公開）: <https://github.com/jdx/mise/releases>。タスクの引数の `usage` と `arg()` の非推奨: <https://mise.jdx.dev/tasks/task-arguments.html>
- uv 0.13.13: <https://pypi.org/project/uv/>。Python 3.15.2 は `mise ls-remote python` の一覧で確認（python.org のリリースノートは【未確認】）
- Node.js 26.15.0 LTS（Lithium）: <https://nodejs.org/dist/index.json>
- pnpm 12.28.0: <https://www.npmjs.com/package/pnpm>
- markdownlint-cli2 0.24.2: <https://www.npmjs.com/package/markdownlint-cli2>
- @redocly/cli 2.88.0: <https://www.npmjs.com/package/@redocly/cli>（OpenAPI 3.2 への対応の範囲は【未確認】）
- OpenAPI Specification 3.2.1: <https://spec.openapis.org/oas/v3.2.1.html>
- RFC 9457 Problem Details（2023-07、RFC 7807 を廃止）: <https://www.rfc-editor.org/rfc/rfc9457>
- SQLite の STRICT テーブル（3.37.0 から）: <https://www.sqlite.org/stricttables.html>。手元は 3.53.4
- Hurl 8.1.0（2026-10-28）: <https://github.com/Orange-OpenSource/hurl/releases>。フィルタ `xpath`・`urlEncode`: <https://hurl.dev/docs/filters.html>
- Playwright 1.65.3（PyPI）: <https://pypi.org/project/playwright/>、@playwright/test 1.65.2: <https://www.npmjs.com/package/@playwright/test>
- Schemathesis 4.35.2: <https://pypi.org/project/schemathesis/>
- Astro 7.4.14（第 1 章が使う版の参考）: <https://www.npmjs.com/package/astro>
- 手本: GlobeMode の作業ルール、複数フレームワークの比較の記録、ツールの選定と差分 CI の設計記録（隣のリポジトリ）
