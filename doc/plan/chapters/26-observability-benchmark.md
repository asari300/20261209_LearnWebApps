# 第 26 章 観測性・性能比較・総まとめ — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約、`app.toml`、`run.py` の起動の仕方）、第 1 章（比較表のページと島）、第 5〜12 章（比べる実装と各章の比較の材料）、第 15 章（Core Web Vitals のしきい値と意味）、第 16 章（同時接続の題材）
- 見積もり: 節 6 個、セッション 6 回（うち 26.2 は実装がそろうたびに再実行する）

## 1. ねらい

- 負荷試験の数字が「何を・どの条件で・何回測った値か」で決まることと、同じ機械で測る側と測られる側が競う影響が分かる。
- 閉じたモデル（同時接続数を固定）と開いたモデル（到着率を固定）の違い、coordinated omission と p99 の読み方が分かる。
- OpenTelemetry のトレース・メトリクス・ログの関係と、OTLP で手元の受け側に送る流れが分かる。
- イベントループ・スレッド・goroutine・async の Rust・アクター（BEAM）で、待ちと CPU の重い処理がどう効くかが分かる。
- キャッシュ（HTTP の検証付きキャッシュ、手前のプロキシ）の効き目を数字で確かめられる。
- 全実装の比較表を読み、数字が「この機械での目安」であることを踏まえてフレームワークを選べる。

## 2. 範囲

- やること: 測り方の手順と実行器、比較の材料の形（`compare/1`）の確定、全実装の比較表、OTel の手元の受け側と代表 3 実装の計装、構造化ログとエラーの記録、プロファイル（フレームグラフ）、並行モデルの小さな実験、キャッシュの実験、Core Web Vitals の測り方、ポータルの比較表のページ、総まとめ（選び方と振り返り）。
- やらないこと: 有償の APM や SaaS（Grafana Cloud、Datadog、Sentry の実環境。名前と置き換え先の対応表だけ）、コンテナを使う受け側（docker が使えない）、Redis などの外部キャッシュ（無い）、CWV のしきい値の解説（第 15 章）、各実装の作り直し（数字が悪くても直さない。設定の違いだけ記録する）、GitHub Actions での測定の実行（ユーザーの判断。13 の問 1）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 26.1 測り方と公平さ | `bench/run_bench.py`、`bench/compare.schema.json`、`bench/README.md`（手順書） | 暖機、回数、中央値、CPU の割り当て、閉じた／開いたモデル | oha 1.17.0、hyperfine 2.0.0、tokei 15.0.0、k6 2.4.0（すべて mise の registry にある） |
| 26.2 全実装の比較表 | `bench/results/<id>.json`、`content/chapters/26-observability-benchmark/compare.json` | 毎秒の要求数、p99、メモリ（PSS）、起動時間、ビルド時間、成果物の大きさ、行数 | 同上 |
| 26.3 観測性 | `bench/otel/README.md`、代表 3 実装の計装（環境変数 `WIKI_OTEL=1` のときだけ有効） | トレース・メトリクス・ログ、OTLP、意味規約、構造化ログ、例外の記録、計装の負担 | otel-desktop-viewer 0.9.1、otel-tui 0.7.6、Jaeger 2.23.0、@opentelemetry/sdk-node 0.302.0、opentelemetry-sdk（PyPI）1.46.1、go.opentelemetry.io/otel v1.48.0 |
| 26.4 プロファイルと並行モデル | `src/<言語>/conc-<model>/`（5 個）、`bench/conc/run.py`、フレームグラフの SVG | ブロッキングの害、スレッドプールと M:N、プロファイラの種類 | py-spy 0.4.4、Go の `net/http/pprof`、Node の `--cpu-prof`、samply 0.13.1（最終リリースが 2025-02） |
| 26.5 キャッシュと CWV | `src/Go/cache-lab/`（キャッシュする逆プロキシ）、`bench/cwv/measure.mjs` | `ETag` と 304、`Cache-Control`、stale-while-revalidate、LCP・CLS・INP の実験室での測り方 | Go 標準の `httputil.ReverseProxy`、lighthouse 13.7.0、web-vitals 6.2.3、Playwright 1.65.x（第 0 章の版） |
| 26.6 総まとめ | ポータルの `/compare` ページ、`content/chapters/26-observability-benchmark/`（選び方、振り返り）、カード、演習 | 比較表の読み方、選び方の観点 | Astro（第 1 章の版） |

### 3.1 公平に測る手順（26.1。`bench/README.md` の正）

1. 測る前: `uptime` の 1 分の load average が 2 未満でなければ待つ（最大 5 分、超えたら中止して記録）。ほかの実装、エディタの言語サーバ、ブラウザを止める。`free -m` の available が 3 GiB 未満なら中止。
2. 1 つずつ起動する。実装は `taskset -c 0-3`（4 コア）、負荷をかける側は `taskset -c 8-11` に分ける。WSL2 では物理コアとの対応が保証されないことを手順書に書く。
3. 本番の設定で起動する（`app.toml` の `[bench] start`。無ければ `[run] start` で、結果に `mode: "dev"` と記録して表で区別する）。ワーカー数は 4 に揃え、揃えられない実装は理由を残す。
4. DB は毎回 `seed.test.json` から作り直した新しい SQLite（ext4 の一時ディレクトリ。`/mnt/c` は不可）。
5. 暖機 10 秒（結果は捨てる）→ 本番 20 秒 × 5 回、回の間に 5 秒休む。表は中央値、最小と最大も残す。
6. シナリオは読み取りだけ: `GET /api/terms?q=http`（JSON）と `GET /terms/http`（HTML）。書き込みは DB の状態が変わるので比較表に入れない（k6 の演習で扱う）。
7. 負荷: 閉じたモデル `oha --no-tui --output-format json -z 20s -c 32`（毎秒の要求数）と、開いたモデル `oha … -q 500 --latency-correction`（p99。500 を出せない実装は欄を「飽和」にする）。
8. 記録: 機械の情報（`nproc`、`uname -r`、メモリ、load average、各ツールの版、git の commit）を結果に含める。

### 3.2 測る項目と定義（26.2）

| 項目（キー） | 定義と測り方 |
| --- | --- |
| `rps` | 閉じたモデル 20 秒の成功応答の毎秒の数（oha の JSON の `summary.requestsPerSec`【未確認: キー名は oha の `schema.json` で確かめる】） |
| `p99_ms` | 開いたモデル毎秒 500 要求での p99 の遅延 |
| `pss_idle_mib`・`pss_peak_mib` | プロセスグループ全体の `/proc/<pid>/smaps_rollup` の Pss の合計。起動直後と、負荷中に 0.2 秒ごとに見た最大（ワーカーが複数の実装で RSS の合計が膨らむのを避けるため PSS） |
| `startup_ms` | 起動から `/healthz` が 200 を返すまで。10 ms ごとに見て 10 回の中央値 |
| `build_s` | `[bench] build` を `hyperfine --runs 3 --prepare '<clean>'` で。ビルドの無い実装は空欄 |
| `artifact_mib` | `[bench] artifact` の `du -sb`（バイナリ、`build/`、`.output/` など）。依存込みかどうかを `note` に書く |
| `image_mib` | コンテナのイメージ。第 19 章が作った実装だけ。無ければ空欄 |
| `loc` | `tokei -o json <src>` の code 行（生成物、ロックファイル、テストを除く。`[bench] src` で対象を指定） |

### 3.3 比較の材料の形 `compare/1`（全章で共通）

置き場は `content/chapters/<NN-slug>/compare.json`（章ごとに 1 個）。ポータルはこのグロブだけを読む。生の回ごとの値は各章の好きな場所でよい（第 26 章は `bench/results/<id>.json`）。

```json
{
  "schema": "compare/1",
  "chapter": "26-observability-benchmark",
  "title": "全実装の比較（読み取り）",
  "measured_at": "2026-12-20T10:00:00+09:00",
  "machine": {"label": "WSL2 16 コア RAM 7 GB", "nproc": 16, "kernel": "6.18.58", "load1": 0.4},
  "columns": [{"key": "rps", "label": "毎秒の要求数", "unit": "req/s", "better": "higher"},
              {"key": "loc", "label": "行数", "unit": "行", "better": null}],
  "rows": [{"id": "wiki-stdlib", "mode": "prod",
            "values": {"rps": {"median": 1830, "min": 1790, "max": 1900, "n": 5}, "loc": 412},
            "note": ""}],
  "caveat": "この機械での目安。一般的な優劣ではない。"
}
```

- `rows[].id` は `app.toml` の `id`（実装でない行は章の中で一意な英小文字とハイフン）。値は数（数えたもの）か `{median,min,max,n}`（測ったもの）か `null`（未測定）。文字列の列は `unit: null` で文字列を入れてよい（例 第 5 章の「既定のレンダリング方式」）。
- `caveat` は必須。`bench/compare.schema.json`（JSON Schema 2020-12）で検査する。
- **既存の章との食い違いの寄せ方**: 第 7 章の `compare.json` は場所が同じなので、形をこの `compare/1` に寄せる。第 5 章の `tests/matrix.result.json` は Playwright の出力なので場所はそのままにし、同じテストが `content/chapters/05-rendering/compare.json` も書く（寄せる側は第 5 章）。第 6 章の `compare.md` は `compare.json` から生成する形に寄せる。第 10 章の 10.3 の表も `compare.json` にする。第 8 章のダッシュボードは第 26 章の `compare.json` を読む。

## 4. 共通お題との関係

- 新しいレベルは作らない。L0〜L1 の読み取りの 2 経路を全実装に当てて測る（契約テストが L1 以上で通った実装だけを測る）。
- `app.toml` に任意の `[bench]` 表を足す提案（第 0 章へ依頼）: `start`（本番の起動）、`build`、`clean`、`artifact`、`src`（行数の対象）、`workers`。
- 計装（26.3）は 3 実装だけ（案: `wiki-fastapi`、`wiki-hono`、Go の `wiki-nethttp`。名前は各章の確定に従う）。`WIKI_OTEL` が無いときは計装を読み込まず、比較表の数字に影響させない。計装の有無での差は演習で測る。
- 並行モデル（26.4）は Wiki ではなく、`GET /io?ms=50`（50 ms 待つ）と `GET /cpu?n=200000`（SHA-256 を n 回）だけの小さなサーバ 5 個で比べる（`conc-node`、`conc-python-async`、`conc-go`、`conc-tokio`、`conc-beam`）。
- キャッシュ（26.5）は任意の実装の前に `cache-lab` を挟み、実装を変えずに `ETag` と保存の効果を測る。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| 全実装の比較表 | 同じ用語集 Wiki を全フレームワークで測った、要求数・遅延・メモリ・起動・行数の一覧 | 並べ替えた比較表の上部 |
| 観測性 OpenTelemetry | 用語の検索 1 回をトレースで追い、DB の問い合わせとログを 1 本の線で結ぶ | トレースのウォーターフォール |
| 並行モデルの実験 | 待ちと計算を混ぜた要求で、イベントループ・スレッド・goroutine・BEAM の違いを見る | 同時接続数と p99 の折れ線 |

- 島: `/compare` ページに並べ替えと列の選択ができる表の島 1 個（第 7 章の案と同じ部品にする）。`content/chapters/*/compare.json` をビルド時に読み、章ごとのタブにする。各表の上に `caveat` と `machine` を必ず出す。
- 並行モデルの折れ線は SVG をビルド時に生成する（JS 不要）。

## 6. 用語の候補

`observability`（観測性）、`opentelemetry`、`otlp`、`trace`（トレース）、`span`（スパン）、`trace-context`（W3C Trace Context）、`metric`（メトリクス）、`histogram`（ヒストグラム）、`structured-logging`（構造化ログ）、`semantic-conventions`（意味規約）、`sampling`（サンプリング）、`error-tracking`（エラーの追跡）、`profiling`（プロファイル）、`flame-graph`（フレームグラフ）、`load-testing`（負荷試験）、`closed-workload-model`（閉じたモデル）、`open-workload-model`（開いたモデル）、`coordinated-omission`、`percentile-latency`（パーセンタイル遅延）、`throughput`（スループット）、`warm-up`（暖機）、`pss`（PSS）、`cold-start`（コールドスタート）、`event-loop`（第 5 章と共有）、`thread-pool`（スレッドプール）、`goroutine`、`async-rust`、`actor-model`（アクターモデル）、`backpressure`（第 16 章と共有）、`http-caching`（HTTP キャッシュ）、`etag`、`stale-while-revalidate`、`reverse-proxy-cache`、`core-web-vitals`（第 15 章と共有）、`lab-vs-field-data`（実験室とフィールドのデータ）、`little-law`（リトルの法則）。

関係の例: `span` broader `trace`／`otlp` related `opentelemetry`／`coordinated-omission` prerequisite `percentile-latency`／`closed-workload-model` alternative `open-workload-model`／`etag` broader `http-caching`。

## 7. Anki のカードの例

目標 36 枚（穴埋め 24、穴埋め選択 12）。

```yaml
- id: Z-OBS-001
  text: 応答が遅れた間に送るはずだった要求を負荷試験の道具が送らず、遅延を過小に見積もる問題を [[coordinated omission]] という。
- id: Z-OBS-002
  text: OpenTelemetry の信号をやり取りする標準のプロトコルは [[OTLP]] で、HTTP の既定のポートは 4318 である。
- id: Z-OBS-003
  text: 系の中の平均の要求数は、到着率と平均の滞在時間の積に等しい。これを [[リトルの法則]] という。
- id: S-OBS-001
  question: 同時接続数を固定して次の要求を前の応答のあとに送る負荷のかけ方は[[]]である。
  choices: ["閉じたモデル", "開いたモデル", "スパイク試験", "ソーク試験"]
  answer: 1
- id: S-OBS-002
  question: 複数のワーカーが共有するページを按分して数えるメモリの指標は[[]]である。
  choices: ["PSS", "RSS", "VSZ", "USS"]
  answer: 1
```

## 8. 小演習の案

1. `bench/run_bench.py` の暖機を 0 秒にして `wiki-stdlib` を測り、1 回目と 5 回目の `rps` の差を作業記録に書く。
2. `-q 500 --latency-correction` を外して同じ実装を測り、p99 がどう変わるかを coordinated omission で説明する。
3. `WIKI_OTEL=1` の有無で `wiki-fastapi` の `rps` と `p99_ms` を測り、計装の負担を割合で出す。サンプリングを 10% にして測り直す。
4. `conc-node` の `/cpu` を `worker_threads` に逃がし、`/io` の p99 が戻ることを確かめる。
5. `cache-lab` の `max-age` を 0 にして `ETag` だけにし、304 の割合と `rps` の変化を測る。

## 9. 前提と環境

- 要るもの（mise の `[tools]` に足す）: `oha`、`hyperfine`、`tokei`、`k6`（registry にある）、`"github:CtrlSpice/otel-desktop-viewer"`、`"github:ymtdzzz/otel-tui"`、`"github:jaegertracing/jaeger"`（どれも Linux x86_64 の単一のバイナリがリリースにある）、`"pipx:py-spy"` か `uvx py-spy`、lighthouse は `pnpm dlx lighthouse@13.7.0`。Chromium は第 0 章の Playwright のものを `CHROME_PATH` で渡す。wrk は採らない（GitHub のリリースが無く mise の registry にも無い。oha で足りる）。
- OTel の受け側: 既定は otel-desktop-viewer（Collector と DuckDB を 1 つにまとめ、4317・4318 で受け、8000 で画面を出し、CLI で問い合わせられる。Linux のバイナリは glibc 2.39 以上で、手元は 2.43）。端末だけで見るときは otel-tui。トレースの UI を比べるときは Jaeger v2（Collector を土台にした単一のバイナリ、`jaeger` をメモリの保存で起動）。どれも同時に 1 個だけ動かす。
- 送る側は環境変数だけで切り替える: `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318`、`OTEL_SERVICE_NAME=<id>`、`OTEL_TRACES_SAMPLER=parentbased_traceidratio`。
- ログ: JS と Python の SDK のログは Development の段階なので、標準出力に 1 行 1 JSON（`ts`、`level`、`msg`、`trace_id`、`span_id`）を書き、受け側へは Go の 1 実装だけ OTLP で送る。
- RAM 7 GB: 測定中は実装 1 個と oha だけ。受け側（数百 MB の見込み【未確認】）は 26.3 のときだけ起動。conc の 5 個も 1 個ずつ。Rust のビルドは `CARGO_BUILD_JOBS=2` のまま。Lighthouse は Chromium 1 個。
- **エージェントができること**: mise での導入、実装の起動と測定、結果のコミット、計装の追加、フレームグラフの生成、文書。
- **ユーザーが行うこと**: `perf` を使うプロファイル（`kernel.perf_event_paranoid` の変更に sudo が要る。samply と cargo の flamegraph が必要とする。代わりに py-spy・pprof・`--cpu-prof` で進める）、Windows 側の電源設定（高パフォーマンス）、GitHub Actions で測るかどうか、Sentry や Grafana Cloud などの SaaS を試すかどうか。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `bench-harness` | 26.1。実行器、スキーマ、手順書。`wiki-stdlib` 1 個で通す。各章へ `compare/1` を知らせる | 第 0 章の 0.4 のあと。早めに行い、第 5〜10 章の比較がこの形で書かれるようにする |
| 2 | `otel-lab` | 26.3 | 1 のあと。代表 3 実装がそろってから。3 と並行できる |
| 3 | `conc-profiling` | 26.4 | 1 のあと。2 と並行できる（同時に測らない。測定の時間帯をずらす） |
| 4 | `cache-cwv` | 26.5 | 1 のあと |
| 5 | `bench-all` | 26.2。全実装を順に測る（約 30 実装 × 約 3 分 ≒ 1.5 時間） | 第 7〜12 章がそろってから。実装が増えたら再実行 |
| 6 | `bench-summary` | 26.6。`/compare`、選び方、振り返り、用語、カード、演習 | 最後 |

## 11. 完了の定義

- 26.1: `uv run bench/run_bench.py selftest`（中央値、PSS の合計、スキーマの検査を固定データで確かめる）が通る。`uv run bench/run_bench.py run src/Python/wiki-stdlib` が `bench/results/wiki-stdlib.json` を書き、5 回分の値と `machine` がある。終了後に待ち受けのポートが残らない（`ss -ltn`）。
- 26.2: `content/chapters/*/compare.json` がすべて `bench/compare.schema.json` に合う（`run_bench.py validate`）。契約テストで L1 以上の全実装に行があり、空欄には `note` で理由がある。全表に `caveat` がある。
- 26.3: 3 実装で `/terms?q=http` を 1 回呼ぶと、受け側に同じ `trace_id` の HTTP サーバのスパンと DB のスパンが 1 本の木で入る（otel-desktop-viewer の CLI の問い合わせで数える【未確認: CLI の問い合わせの書式は 26.3 の最初に確かめる】。できなければ otel-tui の `--from-json-file` 用に Collector の file exporter の出力を `jq` で数える）。ログの行の `trace_id` がスパンと一致する。存在しない slug の 404 と、わざと起こした 500 で、500 だけがスパンの状態 `ERROR` と例外のイベントを持つ。
- 26.4: 5 個の conc が `/io` と `/cpu` に答え、`bench/conc/run.py` が同時接続数 1・8・64・256 の表と SVG を出す。フレームグラフ（Python・Go・Node の 3 枚）がコミットされている。
- 26.5: `cache-lab` の Go のテスト（`go test ./...`）が `If-None-Match` で 304、期限切れで再取得、`Cache-Control: no-store` で保存しないことを確かめる。`measure.mjs` が 3 実装の `/terms/http` の LCP・CLS・TBT を `compare.json` に書く。
- 26.6: ポータルのビルドが通り、`/compare` に全章の `compare.json` が出る。リンク切れと用語の参照切れが 0 件。カードの検証の ERROR 0 件。`mise run md:lint` の警告 0。

## 12. 他章との分担と依頼

- 第 0 章へ: `app.toml` に任意の `[bench]` 表（4 章の 6 キー）を認めてほしい。README 2.3 のディレクトリ表に `bench/`（測定の道具と生の結果）を足してほしい。`run.py` の起動と停止（プロセスグループ、空きポート）の関数を `bench/` から import して使ってよいか。
- 第 1 章へ: `/compare` ページと並べ替えの表の島（第 7 章の島と共通）。`content/chapters/*/compare.json` をビルド時に読む。
- 第 5・6・7・10 章へ: 比較は `content/chapters/<NN-slug>/compare.json` に `compare/1` の形で書いてほしい（3.3 の寄せ方）。第 5 章は `matrix.result.json` から変換して同じ場所に置く。第 6 章の応答時間は 3.1 の手順（暖機・5 回・中央値）に合わせる。
- 第 7〜12 章へ: 各実装に `[bench]` を書き、本番の起動の仕方とワーカー数を README に残す。第 4 章の `handmade` は「フレームワークなし」の基準線として表に入れる。
- 第 8 章へ: ダッシュボードの「比較の結果」は `content/chapters/26-observability-benchmark/compare.json` を読む。
- 第 15 章から: CWV のしきい値と意味を受け取り、この章は測り方（Lighthouse の実験室の値と web-vitals の値）だけを書く。INP は実験室では測れず TBT で代える点を第 15 章と同じ言葉で書く。
- 第 16 章から: WebSocket の同時接続の負荷は k6 の `k6/websockets` で演習 1 問にする（比較表には入れない）。第 19 章から: イメージの大きさ（作られた実装だけ）。

## 13. リスクと未決事項

- WSL2 は Hyper-V の上で、CPU の周波数や Windows 側の負荷で揺れる。同じ実装の 5 回の `max/min` が 1.2 を超えたら結果に `noisy: true` を付け、表で印を付ける。数字は「この機械での目安」と表と解説の両方に書く。
- 測る側と測られる側が同じ機械にいるので、速い実装ほど oha の CPU が上限になる（4 コアで足りるかを 26.1 で確かめ、oha の CPU 使用率も記録する）。
- 本番の設定の公平さ（Node は 1 プロセス、Python は 4 ワーカー、Go と Rust はランタイムが全コアを使う）は揃いきらない。`taskset` で 4 コアに絞ることで揃え、ワーカー数を表の列に出す。
- otel-desktop-viewer は 0.x で、CLI の形が変わりうる。受け側は差し替えられるよう、検査は OTLP と file exporter の出力にも逃げ道を残す。Rust の SDK のトレースは Beta、OTel の Profiles は Development なので、プロファイルは各言語の道具で行い、OTel の Profiles は読み物だけにする。
- ユーザーに聞くこと:
  1. GitHub Actions のランナーでも同じ手順で測るか（測るなら手動の起動だけにし、手元の WSL2 とは別の列にする。GlobeMode の ADR-0034 と同じ扱い）。
  2. 全実装の測定（約 1.5 時間、PC を占有）を、いつ・どの頻度で回すか（各章の完了時ごとか、第 26 章でまとめて 1 回か）。
  3. `perf` を使うプロファイルのために `perf_event_paranoid` を下げてよいか（sudo。下げないなら samply と cargo の flamegraph は扱わない）。

## 14. 出典

確認日はすべて 2026-12-09。

- OpenTelemetry の仕様の状態（ログは Stable、Profiles の OTLP は Development）: <https://opentelemetry.io/docs/specs/status/>。言語ごとの状態（JS・Python のログは Development、Rust のトレースは Beta）: <https://opentelemetry.io/status/>
- @opentelemetry/sdk-node 0.302.0、@opentelemetry/api 1.10.0、@opentelemetry/auto-instrumentations-node 0.84.1: <https://www.npmjs.com/package/@opentelemetry/sdk-node>
- opentelemetry-sdk 1.46.1、opentelemetry-distro 0.67b1: <https://pypi.org/project/opentelemetry-sdk/>
- go.opentelemetry.io/otel v1.48.0（2026-12-03）: <https://proxy.golang.org/go.opentelemetry.io/otel/@latest>。Rust の opentelemetry 0.33.1: <https://crates.io/crates/opentelemetry>
- OpenTelemetry Collector のリリース v0.166.0（2026-11-24）: <https://github.com/open-telemetry/opentelemetry-collector-releases/releases>
- otel-desktop-viewer 0.9.1（2026-12-04。Collector と DuckDB を内蔵、glibc 2.39 以上）: <https://github.com/CtrlSpice/otel-desktop-viewer>
- otel-tui 0.7.6（2026-11-21。4317・4318 で受ける）: <https://github.com/ymtdzzz/otel-tui>
- Jaeger 2.23.0（2026-11-05）: <https://github.com/jaegertracing/jaeger/releases>
- k6 2.4.0（2026-11-12。v2.0.0 で古いコマンドの削除、web-vitals の FID の削除）: <https://github.com/grafana/k6/releases>
- oha 1.17.0（2026-11-14。`--output-format json`、`--latency-correction`）: <https://github.com/hatoo/oha>
- hyperfine 2.0.0（2026-10-07）: <https://github.com/sharkdp/hyperfine/releases>。tokei 15.0.0: <https://github.com/XAMPPRocky/tokei/releases>
- py-spy 0.4.4（2026-11-19）: <https://github.com/benfred/py-spy/releases>。samply 0.13.1（2025-02-01）: <https://github.com/mstange/samply/releases>
- lighthouse 13.7.0: <https://www.npmjs.com/package/lighthouse>。web-vitals 6.2.3: <https://www.npmjs.com/package/web-vitals>
- mise の registry（oha・hyperfine・tokei・k6・bombardier があり、wrk・scc・otel-tui は無い）: 手元の `mise registry`（mise 2026.10.13）
- 手本: GlobeMode の `doc/adr/0034-ui-bench-method.md`（3 回の中央値、しきい値を置かない、手元と Actions の列を分ける。隣のリポジトリ）
- 【未確認】: oha の JSON のキー名、otel-desktop-viewer の CLI の問い合わせの書式と使用メモリ、GitHub Actions の標準ランナーの現行の仕様、WSL2 での `taskset` と物理コアの対応
