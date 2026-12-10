# 第 21 章 Cloudflare とサーバーレス — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`app.toml`）、第 7 章（`wiki-hono` の `app` と `db.ts`）、第 4 章（DNS・TLS・キャッシュの基礎）、第 16 章（`/ws/terms/{slug}` の約束）
- 見積もり: 節 5 個、セッション 5 回（ほかにユーザーが主導する確認の回を手順書ごとに数回）

## 1. ねらい

1. FaaS・エッジ・isolate・コールドスタート・状態を持たないこと・イベント駆動を、コンテナや VM と比べて説明できる。
2. Workers の束縛（binding）で KV・D1・R2・Durable Objects・Queues を使い分け、それぞれの整合性と課金の単位を言える。
3. 第 7 章の Hono のコードを、DB の差し替え口だけ変えて Workers と D1 で動かし、契約テストで同じ物差しにかけられる。
4. Lambda・Cloud Run・Deno Deploy・Vercel との違い（実行の単位、状態、課金、ロックイン）と、WASM・WASI の位置づけを説明できる。
5. 無料枠の範囲で、デプロイ・DNS・キャッシュ・WAF・Tunnel・Access を**自分で**安全に試し、元に戻せる（手順書を使って）。

## 2. 範囲

- やること: 概念の解説、`src/TypeScript/wiki-hono-workers/`（L0〜L2 と拡張）、束縛の小さな実験、ユーザーが主導で確認する手順書 8 本、用語・カード・演習・ポータルのカード。
- やらないこと: **Cloudflare の実環境の操作すべて**（アカウント、ログイン、`wrangler login`、`deploy`、DNS、課金。エージェントは手順書を書くまで）。Workers AI・Vectorize・AI Gateway の実装（第 23 章。この章は束縛の解説と手順書の枠だけ）。Terraform の Cloudflare プロバイダ（第 20 章）。踏み台の構築（第 18 章）。Containers・Workflows・Hyperdrive（コラムで名前だけ）。新しい `cf` CLI（2026-09 から公開ベータ）は解説で触れるだけで、手順は安定版の wrangler で書く。

## 3. 節立て

版は 2026-12-09 に `npm view` などで確かめた（出典は 14）。

| 節 | 作るもの（置き場） | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 21.1 サーバーレスとエッジ | `content/chapters/21-cloudflare-serverless/{01-serverless,02-cloudflare-map,03-compare,04-wasm}.md` と図 | FaaS、isolate とコンテナ、コールドスタート、課金の単位、他社との対比、WASM・WASI | 解説のみ |
| 21.2 Wiki × Workers × D1 | `src/TypeScript/wiki-hono-workers/` | `fetch` ハンドラ、束縛、D1 の非同期 API と `batch()`、マイグレーション、静的アセット | hono 5.0.0、wrangler 4.172.1、@cloudflare/workers-types 5.20261207.1、@cloudflare/vitest-plugin 1.11.1、vitest 5.1.2 |
| 21.3 束縛の実験 | 同じ Worker に `src/ext/{kv-cache,realtime-do,queue-export}.ts` | KV の結果整合とキャッシュ、DO の WebSocket Hibernation（L4）、Queues → H2 の書き出し | miniflare 5.20261207.1、workerd 1.20261207.1 |
| 21.4 手順書 | `content/chapters/21-cloudflare-serverless/runbooks/H1〜H8.md` と `runbooks/_TEMPLATE.md`、`tools/check_runbooks.py` | 安全な試し方、確かめる点、戻し方、無料枠の見張り | wrangler 4.172.1、cloudflared 2026.12.0 |
| 21.5 まとめ | 用語、カード、演習、ポータルのカード | — | — |

### 3.1 wiki-hono-workers の作り（21.2）

- 第 7 章の `wiki-hono` の `app.ts`（ルートと画面）を写し、`db.ts` を D1 用 `db-d1.ts` に差し替える。`index.ts` は `export default app` だけ。型は `wrangler types --env-interface CloudflareBindings` で生成し `Hono<{ Bindings: CloudflareBindings }>`。
- 設定は `wrangler.jsonc`: `name = "wiki-hono-workers"`、`compatibility_date = "2026-12-01"`、`d1_databases = [{ binding: "DB", database_name: "wiki", database_id: "00000000-0000-0000-0000-000000000000", migrations_dir: "migrations" }]`（id は手順書 H2 でユーザーが差し替える）、`send_metrics = false`、`assets = { directory: "./public" }`（`wiki.css`）。
- `migrations/0001_init.sql` は第 0 章の `schema.sql` をそのまま写す。D1 での `PRAGMA foreign_keys` の既定と `BEGIN` の扱いは【未確認】。21.2 の最初に D1 の文書で確かめ、書き込みは `DB.batch([...])` でまとめる。
- 初期データ: `scripts/seed-sql.mjs` が `$WIKI_SEED`（JSON）から `INSERT` 文の SQL を出す。
- 起動（`app.toml` の `start`）は `scripts/start-local.sh`: `--persist-to "$(dirname "$WIKI_DB")/wrangler-state"` に対して `wrangler d1 migrations apply wiki --local`、`wrangler d1 execute wiki --local --file seed.sql`（`terms` が空のときだけ）、最後に `exec wrangler dev --local --ip 127.0.0.1 --port "$PORT"`。
- CSRF は `hono/csrf`、JSON の 415 と 422 は第 7 章と同じ部品を使う。無料枠の「1 回の呼び出しで D1 のクエリ 50 回まで」を超えないよう、詳細ページは関係を 1 回の `batch()` で取る（クエリ数を試験で数える）。
- 案 B（エミュレータを使わない、13 を参照）のために `src/node-d1-shim.ts` を置く。`node:sqlite` の上に D1 と同じ形（`prepare().bind().all()/first()/run()`、`batch()`）を薄く作り、`scripts/start-node.ts` で同じ `app` を Node で起動する。

### 3.2 束縛の実験（21.3）

- KV: `GET /api/terms/{slug}` の応答を 60 秒キャッシュし、書き込みで消す。読んだ直後に古い値が見える場面（結果整合）を解説に書く。
- Durable Objects: 用語ごとに 1 個（`idFromName(slug)`）。第 16 章の約束どおり `GET /ws/terms/{slug}` で `{"type":"presence","count":n}`・`updated`・`deleted` を送る。`ctx.acceptWebSocket()`、`webSocketMessage`・`webSocketClose`、`getWebSockets()` で数える。無料プランは SQLite を使う DO だけなので `migrations` に `new_sqlite_classes` を書く。
- Queues → R2: 書き込みのたびに slug をキューへ送り、消費側が全用語の JSON を R2 の `exports/terms.json` に書く。
- Turnstile は 13 の演習で扱う。サーバ側の検証（`siteverify`）は外への通信なので、試験では `fetch` を差し替えてテスト用の秘密鍵の応答を真似る。

### 3.3 手順書（21.4）

1 本 1 ファイル。書式は `_TEMPLATE.md` に固定し、`tools/check_runbooks.py` が見出しの有無を検査する。

| 見出し | 書くこと |
| --- | --- |
| 目的と所要時間 | 何を確かめるか、目安の分数 |
| 費用と無料枠 | 使う枠（14 の表の数値と確認日）、課金が起きうる操作に【課金】の印 |
| 前提 | 終えておく手順書、手元のコマンド（`wrangler --version` など） |
| 手順 | 番号つき。コマンドはコピーできる形。ダッシュボードの操作は画面の名前で書く |
| 確かめる点 | コマンドと期待する出力（例 `mise run wiki:test` を公開 URL に当てて L2） |
| 戻し方 | 1 手ずつ逆に戻すコマンド（`wrangler rollback`、`wrangler delete`、`wrangler d1 delete` など） |
| 記録 | 日付、版、結果、気づき。ユーザーが書き込み、エージェントが章に反映する |

| 手順書 | 中身 | 連携 |
| --- | --- | --- |
| H1 アカウントと安全 | 2 要素認証、Free プランのまま使う、API トークンは最小の権限と期限つき、`wrangler login` と `logout`、テレメトリを切る設定 | — |
| H2 Wiki を公開 | `wrangler d1 create`、id の差し替え、`d1 migrations apply --remote`、`deploy`、`*.workers.dev` に契約テスト、`wrangler tail` | 第 0 章 |
| H3 ポータルを静的に配る | Astro の静的出力を Workers の静的アセットで配る（`assets.directory` だけの Worker）。Pages との違いと選び方 | 第 1 章 |
| H4 DNS・CDN・キャッシュ・WAF | 自分のドメインがある場合だけ。DNS のレコード、プロキシ（橙の雲）、`cf-cache-status` の見方、キャッシュの規則、WAF のカスタム規則とレート制限 | 第 4 章 |
| H5 Tunnel と Access | `cloudflared` で手元の Wiki を出す（まず `trycloudflare` の一時 URL、次に名前つき）。Access でメール OTP の制限をかける | 第 18 章 |
| H6 DO と WebSocket | 21.3 の DO を公開し、2 つのブラウザで人数が変わること | 第 16 章 |
| H7 Workers AI・Vectorize | 束縛の作成と、1 日 10,000 Neurons の見張り方。中身は第 23 章が書く | 第 23 章 |
| H8 片付けと請求の確認 | 作ったものの一覧を消す、請求の画面で 0 円を確かめる、トークンを失効させる | 全部 |

## 4. 共通お題との関係

- `wiki-hono-workers` は L0〜L2。完了条件は第 0 章の `mise run wiki:test src/TypeScript/wiki-hono-workers`（`app.toml` の `start` を案 A なら `start-local.sh`、案 B なら `start-node.ts` にする）。`framework` は `"Hono on Workers"`。
- 拡張として L4（DO の WebSocket）を足す。第 16 章の `tests/test_realtime.py` を URL だけ変えて当てる。
- 公開した後の確かめ（H2）は、同じ契約テストを `*.workers.dev` に当てる。これはユーザーが行う。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| Wiki × Workers × D1 | 第 7 章の Hono を DB の口だけ替えて Workers と D1 で動かす用語集。契約テストで同じ物差し | 一覧と右下の「Hono on Workers」 |
| サーバーレスとエッジの地図 | FaaS・isolate・コールドスタートと、KV・D1・R2・DO・Queues の使い分けを 1 枚の図で | 束縛の地図 |
| 自分で試す手順書 | アカウントの作成から片付けまで、無料枠のまま確かめて元に戻す 8 本のチェックリスト | 手順書の一覧と進み具合 |

島の案: 手順書の進み具合（各手順書の「記録」に日付があるかを数える。データは `runbooks/status.json` を `check_runbooks.py` が書く）。束縛の選び方を問いに答えて絞る小さな島（KV・D1・R2・DO・Queues）。

## 6. 用語の候補

`serverless` サーバーレス、`faas` FaaS、`edge-computing` エッジコンピューティング、`cold-start` コールドスタート、`v8-isolate` V8 isolate、`stateless` 状態を持たない、`event-driven` イベント駆動、`pay-per-use` 従量課金、`cdn` CDN、`cache-control` Cache-Control、`waf` WAF、`rate-limiting` レート制限、`cloudflare-workers` Cloudflare Workers、`cloudflare-pages` Cloudflare Pages、`workers-static-assets` 静的アセット、`workers-binding` 束縛、`wrangler` Wrangler、`miniflare` Miniflare、`workerd` workerd、`workers-kv` Workers KV、`eventual-consistency` 結果整合性、`d1` D1、`r2` H2、`object-storage` オブジェクトストレージ、`egress-fee` 転送料金、`durable-objects` Durable Objects、`websocket-hibernation` WebSocket Hibernation、`cloudflare-queues` Queues、`workers-ai` Workers AI、`vectorize` Vectorize、`cloudflare-tunnel` Cloudflare Tunnel、`cloudflare-access` Cloudflare Access、`zero-trust` ゼロトラスト、`turnstile` Turnstile、`aws-lambda` AWS Lambda、`cloud-run` Cloud Run、`deno-deploy` Deno Deploy、`webassembly` WebAssembly、`wasi` WASI、`compatibility-date` 互換性の日付。

関係の例。

- `v8-isolate` 代替 `container`（第 19 章）、関連 `cold-start`
- `durable-objects` 関連 `websocket-hibernation`・`websocket`（第 16 章）
- `workers-kv` 前提 `eventual-consistency`
- `cloudflare-access` 上位 `zero-trust`、関連 `cloudflare-tunnel`
- `d1` 上位 `sqlite`（第 0 章）、関連 `serverless-database`

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12）。

```yaml
- id: Z-F21-001
  text: Cloudflare Workers は 1 つのプロセスの中で多数の V8 [[isolate]] を切り替えて動かすため、コンテナよりコールドスタートが短い。
- id: Z-F21-002
  text: Workers の無料プランで、HTTP の要求 1 回に使える CPU 時間は [[10]] ミリ秒までである。
- id: Z-F21-003
  text: Durable Objects で WebSocket を受けるとき、ws.accept() ではなく ctx.[[acceptWebSocket]]() を使うと、接続を保ったまま休止できる。
- id: S-F21-001
  question: 世界中から読むが書き込みが少なく、数十秒の古さを許せる設定値の置き場に向くのは[[]]である。
  choices: ["Workers KV", "Durable Objects", "D1", "Queues"]
  answer: 1
- id: S-F21-002
  question: Durable Objects を Workers の無料プランで使うときに選べる保存の方式は[[]]である。
  choices: ["SQLite", "キーと値", "R2", "KV"]
  answer: 1
```

## 8. 小演習の案

1. `wiki-hono-workers` の詳細ページを `batch()` を使わない書き方に戻し、試験が数える D1 のクエリ数が増えることを確かめる。
2. KV のキャッシュの TTL を 60 秒から 0 に変えたときと、書き込み時に消すのをやめたときの表示の違いを、試験 1 本で示す。
3. DO の `webSocketClose` で人数を送り直すのを忘れた版を作り、第 16 章の試験のどれが落ちるかを当てる。
4. Rust で書いた slug の検証関数を `wasm32-unknown-unknown` にビルドし、Worker から呼んで契約テストを通す（WASM の節の解答例）。
5. 手順書 H4 に「キャッシュの規則を消した後に `cf-cache-status` が `DYNAMIC` に戻る」確かめる点を足す（解答は手順書の差分）。

## 9. 前提と環境

- 要るもの: node 24（第 0 章の mise）、pnpm、wrangler（`devDependencies` に固定。グローバルに入れない）。cloudflared はユーザーだけが入れる（H5）。
- RAM 7 GB: `wrangler dev` は workerd を 1 個起こす。同時に動かすのは `wrangler dev` 1 個とブラウザ 1 個まで。Vitest は `--maxWorkers=1`。
- 外への送信を止める環境変数を、`package.json` のスクリプトと `mise.toml` の `[env]`（この実装の分）に置く: `DO_NOT_TRACK=1`、`WRANGLER_SEND_METRICS=false`、`WRANGLER_SEND_ERROR_REPORTS=false`、`CLOUDFLARE_CF_FETCH_ENABLED=false`。設定ファイルにも `send_metrics = false`。
- **エージェントができること**: 依存の追加（`pnpm add -D wrangler`）、コードと設定、`wrangler types`、`tsc`、案 B の Node での起動と契約テスト、手順書の文章。案 A が許されたら、`wrangler dev --local` と `d1 ... --local` を**ネットワークを切った名前空間**で動かす: `unshare -rn sh -c 'ip link set lo up && <コマンド>'`（手元で sudo なしに動き、外の名前解決が失敗することを確かめた）。
- **ユーザーが行うこと**: アカウント作成、`wrangler login`、`d1 create`・`deploy`・`rollback`・`delete`、DNS・WAF・キャッシュの規則、Tunnel と Access、Turnstile の鍵の発行、Workers AI の利用、請求の確認。手順書の「記録」への書き込み。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `cf-concepts` | 21.1 | いつでも。2 と並行できる |
| 2 | `cf-wiki-workers` | 21.2 | 第 7 章の `js-hono` の後。13 の問 1 の答えを待つ（答えが無ければ案 B で進める） |
| 3 | `cf-bindings` | 21.3 | 2 の後。第 16 章の約束が決まってから |
| 4 | `cf-runbooks` | 21.4 | 2・3 の後（手順書が実物のコマンドを指すため）。第 18・20・23 章の担当と文面を合わせる |
| 5 | `cf-chapter` | 21.5 | 1〜4 の後 |

ユーザーの確認の回は 4 の後に H1 → H2 → H3 →（任意で H4〜H7）→ H8 の順。結果は 5 か次の保守のセッションで反映する。

## 11. 完了の定義

- 21.2: `pnpm install --frozen-lockfile`、`pnpm exec tsc --noEmit`、lint と整形がエラー 0。`mise run wiki:test src/TypeScript/wiki-hono-workers` が L2（案 A は workerd、案 B は Node のシム）。詳細ページの D1 クエリ数が 3 以下であることを試験が確かめる。
- 案 A のとき: すべての `wrangler` の実行が `unshare -rn` の中で終了コード 0（外への通信なしで完結することの証明）。ホームに wrangler の認証の情報が作られていない（`wrangler whoami` は実行しない。`~/.config/.wrangler/` が無いことで確かめる。置き場所は【未確認】で、21.2 の最初に文書で確かめる）。
- 21.3: KV・DO・Queues→R2 の試験（`@cloudflare/vitest-plugin`、案 B なら差し替えの偽物）が通る。第 16 章の `test_realtime.py` が DO の版で通る（案 A のみ）。
- 21.4: `python3 -I tools/check_runbooks.py` が 8 本すべてで必須の見出し 7 個と「戻し方」の手順 1 個以上を見つけ、終了コード 0。手順書のコマンドに実在しない wrangler のサブコマンドが無い（`wrangler <cmd> --help` を案 A の名前空間で当てる。案 B なら目視の一覧）。無料枠の数値に確認日がある。
- 21.5: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カードの検証の ERROR が 0 件。`mise run md:lint` の警告 0。
- どの節も: リポジトリに API トークン・アカウント ID・本物の `database_id` が 0 件（`rg -n '[0-9a-f]{32}'` などで確かめる）。

## 12. 他章との分担と依頼

- 第 7 章へ: `db.ts` の口を**非同期**（Promise を返す）にしてほしい。D1 は非同期 API しか無く、同期の `node:sqlite` に合わせると Workers 版で書き直しになる。`app` は `export default app` で Workers でも読み込める形（Node 専用の import を `app.ts` に入れない）に。
- 第 0 章へ: `app.toml` の `start` がシェルスクリプトでもよいこと、`WIKI_DB` のディレクトリを作業場所として使ってよいことを契約に書いてほしい。
- 第 1 章へ: 公開用に静的出力（`output: "static"`）でビルドできる設定を残してほしい（H3 は `dist/` を静的アセットとして配る）。SSR が要る頁があれば、その頁の一覧を渡してほしい（`@astrojs/cloudflare` 14.4.10 に移すかを判断する）。
- 第 16 章へ: DO 版の `/ws/terms/{slug}` を作る。試験は URL だけ変えて当てたい。
- 第 18 章へ: 踏み台の代わりとしての Tunnel と Access は H5 の手順書をこの章が書き、第 18 章は比較（SSH の踏み台との違い）と相互のリンクを持ってほしい。
- 第 20 章へ: Cloudflare プロバイダで作る資源の名前（`wiki`、`wiki-hono-workers`、キューと R2 のバケットの名前）を `wrangler.jsonc` に合わせてほしい。apply はユーザーが行う。
- 第 23 章へ: Workers AI・Vectorize・AI Gateway の中身と H7 の本文を任せる。この章は束縛の書き方と無料枠の数値だけ渡す。

## 13. リスクと未決事項

### 13.1 手元のエミュレータ（調べた結果）

- アカウントとログイン: `wrangler dev` は既定で束縛を手元の模擬につなぐ。KV・D1・R2・DO・Queues・Workflows は手元で動き、ログインは要らない。Workers AI と Vectorize は手元の模擬が無く、常にアカウントにつながる（Workers AI は手元の開発でも課金される）。
- 外への送信（既定で起きうるもの）: wrangler の利用統計（`sparrow.cloudflare.com`。既定で有効。`DO_NOT_TRACK=1`・`WRANGLER_SEND_METRICS=false`・`send_metrics = false` で止まる）、エラー報告（未設定なら毎回たずねる。`WRANGLER_SEND_ERROR_REPORTS=false`）、npm の更新確認（`registry.npmjs.org`。3 秒で打ち切り、1 時間の控え。止める設定は文書に無く【未確認】）、Miniflare の `cf.json` の取得（`workers.cloudflare.com`。`CLOUDFLARE_CF_FETCH_ENABLED=false`）、Miniflare の Local Explorer（`/cdn-cgi/local/explorer`）の利用統計（設定の `enabled` で止まるが、上の環境変数と連動するかは【未確認】）。devtools のキーを押すとブラウザが `devtools.devprod.cloudflare.dev` を開く。
- 以上から「設定だけで外へ何も送らない」とは言い切れない。`unshare -rn` で名前空間ごとネットワークを切れば、送ろうとしても届かない（失敗は黙って捨てられる作り）。

| 案 | 中身 | 良い点 | 弱い点 |
| --- | --- | --- | --- |
| A 使う | 9 の環境変数を置き、wrangler・Miniflare・workerd を `unshare -rn` の中でだけ動かす | 本物の workerd で契約テストと DO の試験ができる | 依存の取得（`pnpm install`）では npm へ通信する。`unshare` が使えない環境では守りが環境変数だけになる |
| B 使わない | wrangler は `devDependencies` に置くだけで実行しない（`wrangler types` も手書きの型で代える）。契約テストは Node のシムで当てる | 外への送信が起きない | workerd との差（`nodejs_compat`、D1 の細部、DO）は確かめられず、H2 でユーザーが初めて気づく |

### 13.2 ほかのリスク

- Cloudflare は Pages より Workers の静的アセットを新規に勧めているが、Pages の終了日は見つからなかった。H3 は Workers を主、Pages を従に書く。
- 料金表の Vectorize は「Free の列がある」のに「有料プランだけ」とも書かれていて食い違う（14）。H7 には両方を書き、ユーザーがダッシュボードで確かめる点にする。
- wrangler は週に数回出る（4.172.1 は 2026-12-08）。手順書には確認した版を書き、`--help` での確かめを手順に入れる。
- 新しい `cf` CLI と `cloudflare.config.ts` が `wrangler.jsonc` を置き換える可能性がある（ベータ）。安定版が出たら移行の節を足す。

### 13.3 ユーザーに聞くこと

1. 手元のエミュレータ（wrangler の `dev --local`、Miniflare、workerd）をエージェントが使ってよいか。案 A（ネットワークを切った名前空間の中だけで使う）か案 B（使わない）か。
2. 手順書で使う自分のドメインはあるか（無ければ H4 は `*.workers.dev` でできる範囲に縮め、DNS は読み物だけにする）。
3. ポータルを公開する予定はあるか（あるなら H3 を必須に、無ければ任意の手順書にする）。

## 14. 出典

確認日はすべて 2026-12-09。

- npm のレジストリ（`npm view <pkg> version`）: wrangler 4.172.1、miniflare 5.20261207.1、workerd 1.20261207.1、@cloudflare/workers-types 5.20261207.1、@cloudflare/vitest-plugin 1.11.1（peer は vitest `^4.1.0 || ^5.0.0`）、@cloudflare/vitest-pool-workers 0.23.0（2026-10-07 で更新が止まり、peer は vitest ^4.1。使わない）、vitest 5.1.2、hono 5.0.0、@astrojs/cloudflare 14.4.10、@cloudflare/vite-plugin 2.0.1、create-cloudflare 2.75.6、cf 1.0.0 — <https://www.npmjs.com/package/wrangler> ほか
- wrangler 4.172.1 と miniflare 5.20261207.1 の公開パッケージの中身（外への URL と送信の条件。`npm pack` で取得して読んだ）
- cloudflared 2026.12.0（2026-12-03）: <https://github.com/cloudflare/cloudflared/releases>
- Workers の料金（Workers・KV・D1・R2・DO・Queues・Vectorize の無料枠。ページの更新 2026-12-08。R2 の標準の保存単価は 2027-01-01 からの値と書かれている）: <https://developers.cloudflare.com/workers/platform/pricing/>
- Workers の制限（無料: CPU 10 ms、メモリ 128 MB、サブ要求 50、Worker 100 個、静的アセット 20,000 ファイル・1 ファイル 25 MiB）: <https://developers.cloudflare.com/workers/platform/limits/>
- D1 の制限（無料: 1 DB 500 MB、10 DB、1 回の呼び出しでクエリ 50、Time Travel 7 日）: <https://developers.cloudflare.com/d1/platform/limits/>
- Workers AI の料金（1 日 10,000 Neurons、超過は 1,000 Neurons あたり $0.011、無料プランは超過不可）: <https://developers.cloudflare.com/workers-ai/platform/pricing/>
- 手元の開発と束縛の既定（Workers AI・Vectorize は手元の模擬なし、DO は常に手元、「Miniflare は堅牢なサンドボックスではない」）: <https://developers.cloudflare.com/workers/development-testing/>
- 設定ファイル（`send_metrics`、`remote`）: <https://developers.cloudflare.com/workers/wrangler/configuration/>
- 環境変数（`WRANGLER_SEND_METRICS`、`WRANGLER_SEND_ERROR_REPORTS`、`CLOUDFLARE_CF_FETCH_ENABLED`）: <https://developers.cloudflare.com/workers/wrangler/system-environment-variables/>
- wrangler のテレメトリ（集める項目、`DO_NOT_TRACK`、`wrangler telemetry disable`）: <https://github.com/cloudflare/workers-sdk/blob/main/packages/wrangler/telemetry.md>
- Pages から Workers の静的アセットへ: <https://developers.cloudflare.com/workers/static-assets/migrate-from-pages/>（Pages の終了日は見つからず【未確認】）
- DO の WebSocket Hibernation: <https://developers.cloudflare.com/durable-objects/best-practices/websockets/>
- Turnstile のテスト用の鍵: <https://developers.cloudflare.com/turnstile/troubleshooting/testing/>
- Hono の Workers の始め方: <https://hono.dev/docs/getting-started/cloudflare-workers>
- `cf` CLI の公開ベータ（2026-09-28）: <https://developers.cloudflare.com/changelog/post/2026-09-28-cloudflare-cli-beta/>
- Zero Trust の無料プラン（50 ユーザーまで）: <https://www.cloudflare.com/plans/zero-trust-services/>（検索の要約による。Tunnel の料金は【未確認】）
- Lambda・Cloud Run・Deno Deploy・Vercel の現行の制限と料金は【未確認】。21.1 のセッションで各社の公式の料金ページを確かめる。
