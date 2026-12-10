# 第 6 章 DB と API 設計 — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（共通お題の契約: OpenAPI・SQLite のスキーマ・`seed.json`）、第 1 章（ポータル）、第 2 章（用語）、第 3 章（Anki）、第 4 章（HTTP/2。gRPC の前提）
- 見積もり: 節 6 個、セッション 6 回

## 1. ねらい

- 第 0 章の契約（`spec/wiki/` の OpenAPI と SQLite のスキーマ）を、なぜその形なのかまで説明できる。
- スキーマ・マイグレーション・ORM とクエリビルダの違いを知り、N+1 を自分で再現して直せる。
- トランザクションとインデックスの効き目を `EXPLAIN QUERY PLAN` で確かめられる。
- FTS5 で日本語と英語の混ざった用語を検索するときの限界（trigram の 3 文字の壁）と回避策が分かる。
- REST（Problem Details・ページング・冪等性・版）と、GraphQL・gRPC/Connect・tRPC・JSON-RPC の違いを、同じ読み取り API で見比べて説明できる。

## 2. 範囲

やること:

- SQL と SQLite、PostgreSQL との違い（方言、型、並行性）、スキーマ設計、マイグレーション、ORM とクエリビルダ、N+1、トランザクション、インデックス、FTS5。
- REST、OpenAPI 3.x、RFC 9457、カーソルとオフセットのページング、`Idempotency-Key`、版の管理。
- 形式の比較: GraphQL、gRPC と Connect、tRPC、JSON-RPC 2.0（MCP の土台として第 24 章へ渡す）。
- Redis（と Valkey）のキャッシュとキューは解説と図だけ。

やらないこと:

- 共通お題の契約を決め直すこと（第 0 章の持ち物。改善案は第 0 章への依頼にする）。
- 各フレームワークでの L1・L2 の実装（第 7〜12 章）。契約テストの書き方（第 17 章）。
- SQL インジェクションの攻撃演習（第 13 章）。D1 など Cloudflare の DB（第 21 章）。GraphQL の subscription と gRPC のストリーミング（第 16 章）。性能の比較表（第 26 章）。
- Redis の常駐と運用。

## 3. 節立て

版は 2026-12-09 に確認した。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 6.1 SQL と契約のスキーマを読む | `src/SQL/db-lab/` に `.sql` と期待出力 `.expected`、`run.sh` | DDL、制約、JOIN、再帰 CTE（上位・下位の木）、トランザクション、`EXPLAIN QUERY PLAN` | sqlite3 CLI 3.53.4（手元）、SQLite 最新 3.55.0（2026-12-07） |
| 6.2 FTS5 と日本語 | `db-lab/fts/` の比較 SQL と結果表 | unicode61 と trigram の違い、外部コンテンツ表と同期トリガ、2 文字以下の扱い | FTS5（SQLite 同梱） |
| 6.3 ORM・クエリビルダ・N+1 | `src/TypeScript/db-access/`（同じ 3 つの問い合わせを生 SQL・Kysely・Drizzle で書く） | マイグレーション、型付きクエリ、N+1 の再現と解消、トランザクション境界 | `node:sqlite`（Node 24.23.0 同梱、SQLite 3.54.1、安定度 1.2 RC）、kysely 0.29.9、drizzle-orm 0.45.4、drizzle-kit 0.31.11 |
| 6.4 PostgreSQL との違いとキャッシュ | `db-lab/pg/` に同じ SQL の PG 版と差分表、PGlite で流すスクリプト | 型（`TEXT` と `varchar`、`jsonb`）、`RETURNING`、`tsvector`、MVCC と SQLite の単一書き込み、キャッシュとキューの位置づけ | PostgreSQL 19.0（2026-11-19）、@electric-sql/pglite 0.6.3 |
| 6.5 REST と OpenAPI を読み解く | `content/chapters/06-db-api/` の解説、OpenAPI の注釈つき抜粋、lint 設定 | リソース設計、RFC 9457、ページング、冪等性、版、OpenAPI 3.1 と 3.2 の差 | OpenAPI 3.2.1（2026-09-10 公開）、@redocly/cli 2.88.0 |
| 6.6 API の形式を見比べる | `src/TypeScript/api-styles/`（用語の一覧・詳細を REST・GraphQL・Connect/gRPC・tRPC・JSON-RPC で出す） | スキーマ駆動とコード駆動、HTTP キャッシュの効き方、エラーの表し方、生成コード | hono 5.0.0、graphql 17.1.0、graphql-yoga 6.2.0、@connectrpc/connect(-node) 2.3.2、@bufbuild/protobuf 2.17.0、@bufbuild/buf 1.76.0、@trpc/server 11.36.8 |

### 3.1 言語を TypeScript に絞る理由

- tRPC は TypeScript 専用。ほかの 4 形式も 1 つの Node プロセスで並べられる（Connect-ES は 1 つのハンドラで gRPC・gRPC-Web・Connect の 3 プロトコルに応える）。
- Node 24 は `node:sqlite` を同梱し、FTS5 の trigram も動く（手元で確認）。ネイティブのビルドが要らない。
- PGlite（WASM の PostgreSQL）も同じ Node で動き、sudo なしで PG の方言を試せる。
- 依存はすべて npm にあり、`pnpm` だけで揃う。

### 3.2 作業の具体（6.6 の例）

- 置き場所: `src/TypeScript/api-styles/`。`package.json`、`proto/glossary/v1/glossary.proto`、`buf.gen.yaml`、`src/{rest,graphql,connect,trpc,jsonrpc}.ts`、`src/db.ts`（`node:sqlite` で `spec/wiki/seed.json` を読み込んだ DB を開く）、`test/compare.test.ts`。
- 1 プロセス・1 ポート（既定 8606）で、パスを分ける: `/rest/terms`、`/graphql`、`/connect/glossary.v1.GlossaryService/*`、`/trpc/*`、`/jsonrpc`。
- 検査: `pnpm test`（`node --test`）で、5 形式から取った同じ用語の slug・名称・関係が一致することを確かめる。`pnpm exec buf lint` と `pnpm exec buf generate` の差分 0。gRPC は `buf curl --protocol grpc --http2-prior-knowledge` で 1 回呼ぶ。
- 結果の表（リクエストとレスポンスのバイト数、HTTP キャッシュが効くか、エラーの形）を `content/chapters/06-db-api/compare.md` に生成する。

## 4. 共通お題との関係

- 共通お題の実装は作らない。代わりに、第 0 章の契約を読み解く教材と、同じデータを使う実験（`db-lab`、`db-access`、`api-styles`）を作る。
- 使うのは L1 の読み取り（一覧・詳細・検索）だけ。`spec/wiki/` のファイルは読むだけで書き換えない。
- 6.5 では L2 の書き込み（作成・更新・削除）を題材に、冪等性と Problem Details を解説する。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| DB と API 設計 | 用語集のスキーマと API を読み解き、N+1 や全文検索、5 つの API 形式を手を動かして確かめる | 5 形式のレスポンスを並べた画面 |
| API 形式の見比べ | 同じ用語の一覧を REST・GraphQL・gRPC・tRPC・JSON-RPC で出し、形と大きさを比べる | 比較表 |

- 島の案: 用語の slug を入れると、5 形式のリクエストとレスポンスを横に並べて見せる静的な表示（生成済みの JSON を読むだけ。サーバは要らない）。
- 島の案: 検索語を入れると、unicode61 と trigram の当たり方の違いを示す表（結果は 6.2 で生成した JSON）。

## 6. 用語の候補

| slug | 日本語名 | slug | 日本語名 |
| --- | --- | --- | --- |
| `sql` | SQL | `rest` | REST |
| `sqlite` | SQLite | `openapi` | OpenAPI |
| `postgresql` | PostgreSQL | `problem-details` | Problem Details（RFC 9457） |
| `schema` | スキーマ | `pagination` | ページング |
| `migration` | マイグレーション | `cursor-pagination` | カーソルページング |
| `orm` | ORM | `idempotency` | 冪等性 |
| `query-builder` | クエリビルダ | `idempotency-key` | Idempotency-Key |
| `n-plus-one-problem` | N+1 問題 | `api-versioning` | API の版管理 |
| `transaction` | トランザクション | `graphql` | GraphQL |
| `acid` | ACID | `grpc` | gRPC |
| `isolation-level` | 分離レベル | `protocol-buffers` | Protocol Buffers |
| `index` | インデックス | `connect-protocol` | Connect |
| `query-plan` | 実行計画 | `trpc` | tRPC |
| `full-text-search` | 全文検索 | `json-rpc` | JSON-RPC |
| `fts5` | FTS5 | `cache` | キャッシュ |
| `tokenizer` | トークナイザ | `redis` | Redis |
| `trigram` | トライグラム | `message-queue` | メッセージキュー |
| `recursive-cte` | 再帰 CTE | `mvcc` | MVCC |

関係の例:

- `fts5` 上位 `full-text-search`、`trigram` 関連 `fts5`
- `problem-details` 仕様 RFC 9457（代替: RFC 7807 を廃止）
- `n-plus-one-problem` 関連 `orm`、前提 `query-plan`
- `connect-protocol` 代替 `grpc`、前提 `protocol-buffers`
- `json-rpc` 関連 `model-context-protocol`（第 24 章の語）

## 7. Anki のカードの例

目標は 40 枚（穴埋め 25、穴埋め選択 15）。

```yaml
cards:
- id: Z-DBAPI-001
  text: HTTP API のエラーを JSON で表す形式 Problem Details を定めた現行の RFC は [[9457]] である。
  note: RFC 7807 を廃止して置き換えた。メディアタイプは application/problem+json。
- id: Z-DBAPI-002
  text: SQLite の FTS5 で trigram トークナイザを使うと、MATCH で引ける語は [[3]] 文字以上に限られる。
- id: Z-DBAPI-003
  text: SQLite で問い合わせがインデックスを使うかは [[EXPLAIN QUERY PLAN]] で確かめる。
```

```yaml
cards:
- id: Q-DBAPI-001
  question: 一覧を 1 回取り、各行の関連を 1 回ずつ問い合わせて回数が膨らむ問題を[[]]という。
  choices:
  - N+1 問題
  - デッドロック
  - ファントムリード
  - ロストアップデート
  answer: 1
- id: Q-DBAPI-002
  question: 1 つのハンドラで gRPC・gRPC-Web・[[]]の 3 つのプロトコルに応えられるのが Connect-ES の特徴である。
  choices:
  - GraphQL
  - Connect
  - JSON-RPC
  - tRPC
  answer: 2
```

## 8. 小演習の案

1. `db-lab`: 上位語のない用語を引く SQL を書き、`EXPLAIN QUERY PLAN` で `SCAN` を `SEARCH` に変えるインデックスを足す。
2. `db-access`: Drizzle 版の一覧が N+1 になっている箇所を、1 回の JOIN（または `IN`）に直し、問い合わせ回数を数える検査を通す。
3. `db-lab/fts`: 2 文字の日本語（例「検索」）で当たらない問題を、`LIKE` への切り替えで直す。
4. `api-styles`: 存在しない slug への応答を、REST では RFC 9457、GraphQL では `errors`、Connect では `not_found` で返し、テストを足す。
5. `api-styles`: REST の一覧をオフセットからカーソルのページングに変え、途中で用語が増えても重複しないことを確かめる。

解答例は `content/chapters/06-db-api/exercises/` に置く。

## 9. 前提と環境

| ツール | 状態 | 入れ方 |
| --- | --- | --- |
| sqlite3 CLI | ある（3.53.4） | 不要 |
| Node 24、pnpm | ある | 不要。`node:sqlite` は同梱 |
| buf | 無い | npm の `@bufbuild/buf` を devDependency に入れる（mise の `buf` でもよい） |
| PGlite | 無い | npm の `@electric-sql/pglite`。sudo 不要 |
| PostgreSQL 本体と psql | 無い | 任意。mise の `postgres` は既定がソースからのビルドで、readline などの開発ヘッダ（手元に無い）が要る。`conda:postgresql` の既製バイナリなら sudo 不要の見込み【未確認】 |
| Redis / Valkey | 無い | 入れない。解説だけ |

- RAM 7 GB: 同時に動かすのは `api-styles` の 1 プロセスだけ。PGlite は使うときだけ起こす。
- **エージェントができること**: 上の npm 依存の導入、`db-lab` の実行、PGlite での PG の確認、全テスト。
- **ユーザーが行うこと**: 本物の PostgreSQL を使いたい場合の導入（ビルドに要るヘッダを `sudo apt install` で入れる、または既製バイナリの採用を決める）。クラウドの DB は使わない。
- SQLite だけで済む範囲: 6.1〜6.3、6.5、6.6 の全部。PG が要るのは 6.4 の差分の確認だけで、PGlite で足りる。PGlite で確かめられないもの（複数接続の並行性、拡張の導入）は解説にとどめる。

## 10. セッション分割

| 順 | `<topic>` 候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `db-lab` | 6.1 と 6.2 | 第 0 章の契約が固まってから。2 と並行可 |
| 2 | `api-openapi-reading` | 6.5 の解説と lint | 1 と並行可 |
| 3 | `db-access` | 6.3 | 1 のあと |
| 4 | `db-postgres` | 6.4 | 1 のあと。3 と並行可 |
| 5 | `api-styles` | 6.6 | 1 のあと。3・4 と並行可（RAM のため 2 本まで） |
| 6 | `db-api-cards` | 用語の追加、Anki、ポータルのカード、相互検証 | 最後 |

各セッションは自分の節の用語とカードの下書きも出し、6 で揃える。

## 11. 完了の定義

- `bash src/SQL/db-lab/run.sh` が全 `.sql` を流し、`.expected` との差分 0 で終わる（終了コード 0）。
- `pnpm -C src/TypeScript/db-access test` が通り、N+1 の検査（問い合わせ回数の上限）が含まれる。
- `pnpm -C src/TypeScript/db-access run pg` が PGlite で `db-lab/pg/*.sql` を流して成功する。
- `pnpm -C src/TypeScript/api-styles test` が通り、5 形式の結果が一致する。`buf lint` が通り、`buf generate` 後の `git diff --exit-code` が 0。
- `pnpm exec redocly lint spec/wiki/openapi.yaml` の error が 0（warning は解説の題材にしてよい）。
- 両パッケージで lint と整形の検査（第 0 章の規約に従う）が通る。
- 解説・用語・カード・ポータルは README 2.5 の条件（ビルド成功、リンク切れと参照切れ 0、カード検証の ERROR 0）。

## 12. 他章との分担と依頼

- 第 0 章へ: スキーマを SQL のファイル（案 `spec/wiki/schema.sql`）で出す。次を契約で決めてほしい（本章は理由の解説を受け持つ）: エラーの形を RFC 9457 にするか、ページングをカーソルにするか、検索を FTS5 trigram ＋ 2 文字以下は `LIKE` にするか、OpenAPI を 3.1 と 3.2 のどちらで書くか。
- 第 2 章へ: 用語の日本語名・読み・別名を検索対象の列として `seed.json` に残す。
- 第 4 章から: HTTP/2 と HTTP のキャッシュの解説を受け取る（gRPC と GET の比較の前提）。
- 第 13 章へ: SQL インジェクションは第 13 章。本章はプレースホルダの使い方だけ示し、リンクする。
- 第 16 章へ: GraphQL の subscription と gRPC のストリーミングは渡す。
- 第 17 章へ: `db-lab` と `api-styles` の検査を CI に載せる。契約テストの解説は第 17 章。
- 第 21 章へ: D1 と SQLite の違いは第 21 章で、本章の `db-lab` を参照してよい。
- 第 24 章へ: JSON-RPC 2.0 の解説と `api-styles` の `/jsonrpc` を、MCP の土台として渡す。
- 第 26 章へ: N+1 の有無と形式ごとの応答時間を、比較表の材料として渡す。

## 13. リスクと未決事項

- `node:sqlite` は Node 24 で安定度 1.2（RC）。API が変わったら `better-sqlite3`（13.2.0）に切り替える。Drizzle と Kysely が `node:sqlite` を直接扱えるかは【未確認】。扱えなければ方言だけ借りて実行は自前にする。
- OpenAPI 3.2 への lint や生成ツールの対応は【未確認】。第 0 章が 3.1 を選ぶなら 3.2 の差は解説だけにする。
- trigram は索引が本文の数倍になる【未確認】。用語集の規模なら問題ない見込み。
- 日本語の形態素解析のトークナイザ（拡張の読み込みが要る）は扱わない。読み（かな）での検索は別列で行う案。

ユーザーに聞くこと:

1. 本物の PostgreSQL を手元に入れるか（PGlite だけで済ませてよいか）。入れるなら sudo で開発ヘッダを入れてもらえるか。
2. 比較の実装を TypeScript 1 本に絞ってよいか（Go や Rust の gRPC は第 9・10 章に任せる）。
3. 日本語の 2 文字以下の検索を `LIKE` で補う方針でよいか（形態素解析は入れない）。

## 14. 出典

確認日はすべて 2026-12-09。

- SQLite の変更履歴（3.55.0、2026-12-07）: <https://sqlite.org/changes.html>（3.55.0 の変更点の中身は【未確認】）
- SQLite FTS5（trigram トークナイザ）: <https://sqlite.org/fts5.html>（動作は手元の sqlite3 3.53.4 と `node:sqlite` で確認）
- PostgreSQL の版（19.0、2026-11-19）: <https://www.postgresql.org/versions.rss>、<https://www.postgresql.org/about/news/postgresql-19-released-3449/>（19 の主な変更点は【未確認】）
- OpenAPI 仕様の版（3.2.1、2026-09-10）: <https://spec.openapis.org/oas/>、<https://github.com/OAI/OpenAPI-Specification/releases>
- RFC 9457 Problem Details（RFC 7807 を廃止）: <https://www.rfc-editor.org/rfc/rfc9457>
- GraphQL 仕様（September2026 版、2026-11-12 公開）: <https://github.com/graphql/graphql-spec/releases>
- Node.js `node:sqlite`（安定度 1.2）: <https://nodejs.org/docs/latest-v24.x/api/sqlite.html>
- npm の版（`npm view <pkg> version`）: <https://www.npmjs.com/package/@connectrpc/connect>、<https://www.npmjs.com/package/@bufbuild/buf>、<https://www.npmjs.com/package/graphql-yoga>、<https://www.npmjs.com/package/@trpc/server>、<https://www.npmjs.com/package/drizzle-orm>、<https://www.npmjs.com/package/kysely>、<https://www.npmjs.com/package/@electric-sql/pglite>、<https://www.npmjs.com/package/@redocly/cli>、<https://www.npmjs.com/package/hono>
- mise の registry（`postgres`・`redis`・`buf`・`grpcurl` の提供元）: `mise registry` の出力（mise 2026.10.13）
- JSON-RPC 2.0: <https://www.jsonrpc.org/specification>（2013 年から改訂なしかは【未確認】）
- Connect のプロトコル: <https://connectrpc.com/docs/protocol>（中身の確認は【未確認】）
