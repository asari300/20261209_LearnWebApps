# 第 23 章 LLM アプリ — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`seed.test.json`）、第 6 章（FTS5 trigram）、第 8 章（`wiki-fastapi` の L2）、第 16 章（SSE の基礎）、第 2・3 章（用語とカード）。第 7 章の `wiki-hono` は 23.8 だけが使う
- 見積もり: 節 8 個、セッション 8 回（ほかに、ユーザーが主導する実 API の確認が 2 回）

## 1. ねらい

- Messages API の要求と応答（`content` のブロック、`stop_reason`、`usage`）を読み、ストリーミング・構造化した出力・プロンプトのキャッシュ・バッチを、用途とコストで使い分けられる。
- RAG を「検索」と「生成」に分け、数百語の用語集では FTS5・ベクトル検索・全部を文脈に入れる方式のどれが足りるかを、評価の数字で決められる。
- 引用（`search_result` ブロック）で、答えの根拠を用語の slug まで辿れる UI を作れる。
- 評価（検索の再現率、答えの採点）、コスト、遅延を測ってから、モデルと effort を選べる。
- OWASP の LLM 向けの Top 10（2026 年版）で、間接的なプロンプトインジェクションと出力の扱いの誤りを、自分のアプリで再現して塞げる。
- ツールの使用・エージェント・手元の LLM が、同じ Messages の形の上にあることが分かる。

## 2. 範囲

- やること: Claude API（Messages、ストリーミング、ツールの使用、構造化した出力、キャッシュ、バッチ、トークンとコスト、モデルの選び方）、埋め込みとベクトル検索（sqlite-vec）、チャンク、引用、評価、ガードレール、LLM のセキュリティ（この章が持ち主）、手元の LLM（llama.cpp）、Claude Agent SDK の小さな例、共通お題の L5。
- やらないこと: MCP サーバ（第 24 章）、ブラウザの中の LLM と WebGPU（第 25 章）、Workers AI（第 21 章）、ファインチューニング、Managed Agents（触れるだけ）、pgvector の実装（PostgreSQL が手元に無いので、第 6 章の PGlite の上で SQL を読むだけ）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 23.1 Claude API の基本 | `src/Python/llm-lab/basics/` の 6 本（`01_messages.py`〜`06_batch.py`）と録った応答 | ブロック、`stop_reason`、ストリームのイベント、`output_config.format`、`cache_control` と最小 512 トークン、Batch の 50% 引き | anthropic（PyPI）2.18.0、API の版 2026-10-21 |
| 23.2 検索の比較 | `llm-lab/retrieval/`: FTS5（BM25）・ベクトル（sqlite-vec）・両者の融合（RRF）・全部入りの 4 方式 | チャンクの単位（用語 1 個 = 1 チャンク）、埋め込み、近傍検索、再現率@k | sqlite-vec 0.1.9、fastembed 0.9.1、`paraphrase-multilingual-MiniLM-L12-v2`（384 次元、約 0.22 GB） |
| 23.3 L5（FastAPI） | `wiki-fastapi` に `POST /api/ask`（SSE）と詳細ページの質問欄 | 検索 → `search_result` ブロック → 引用つきのストリーム、キーを持たないテスト | FastAPI 0.166.0 の `fastapi.sse`（0.135.0 から） |
| 23.4 評価・コスト・遅延 | `llm-lab/eval/`: 質問 40 問、検索の自動評価、答えの採点の手順、コスト表 | 再現率@5・MRR、採点の基準、TTFT と全体の時間、`usage` からの料金計算 | 標準ライブラリだけ（採点は 23.1 の SDK） |
| 23.5 セキュリティ | `llm-lab/security/` の攻撃の用語データと、`wiki-fastapi` の守りと試験 | OWASP LLM Top 10 2026 の各項目と、この Wiki での具体例 | OWASP Top 10 for LLM Applications 2026、Agentic Top 10 2026 |
| 23.6 ツールとエージェント | `llm-lab/tools/`（`search_terms`・`get_term` の手動ループ）、`llm-lab/agent/`（用語の誤りを指摘するだけの読み取り専用エージェント） | ツールの定義と `tool_result`、強制の `tool_choice` が使えないモデル、権限を絞ったエージェント | claude-agent-sdk 0.2.190 |
| 23.7 手元の LLM | `llm-lab/local/`: llama-server に同じ SDK のコードを向ける手順と、速度の記録 | 量子化、CPU だけの推論の速度、互換 API の限界 | llama.cpp の `llama-server`（`/v1/messages` 互換）、版は【未確認】 |
| 23.8 L5（Hono） | `wiki-hono` に同じ `POST /api/ask` | 同じ契約を TS の SDK と Web 標準のストリームで満たす | @anthropic-ai/sdk 1.18.0、hono 5.0.0、`node:sqlite` |

### 3.1 置き場所

```text
src/Python/llm-lab/                 # 独立の uv プロジェクト。.python-version は 3.14
  basics/ retrieval/ eval/ security/ tools/ agent/ local/
  llm_lab/backend.py                # fake・replay・anthropic の切り替え（下の 3.2）
  cassettes/*.jsonl                 # 録った応答（ユーザーが録ってコミットする）
  tests/
src/Python/wiki-fastapi/wiki_fastapi/ask/{routes.py,retrieve.py,backend.py,prompt.py}
src/Python/wiki-fastapi/static/ask.js, tests/test_ask.py, tests/cassettes/
src/TypeScript/wiki-hono/src/ask.ts, test/ask.test.ts
content/chapters/23-llm/  content/cards/23-llm/
```

- `llm-lab` を Python 3.14 にする理由: onnxruntime 1.32.0（fastembed が使う）の wheel が cp311〜cp314 だけで、3.15 が無い。voyageai 0.6.1 も `requires_python <3.15`。`wiki-fastapi`（3.15）には埋め込みの依存を入れない。
- 埋め込みは Anthropic に無い（公式の文書が Voyage AI を案内）。既定は手元の fastembed（キー不要・CPU で動く）。Voyage（`voyage-4-lite` など）は `VOYAGE_API_KEY` があるときだけ使う比較の行にし、エージェントは呼ばない。
- ベクトルは `llm-lab` が作って `retrieval/vectors.db` に置く（コミットしない。`uv run python -m retrieval.build` で作り直せる）。

### 3.2 LLM の呼び先の切り替え（キーを持たないテストのため）

| `WIKI_LLM`（llm-lab は `LLM_BACKEND`） | 中身 | 誰が使う |
| --- | --- | --- |
| `fake`（既定） | 検索の結果から決まった文を作り、`sources`・`delta`・`citation`・`done` を同じ形で出す。ネットワークに出ない | エージェント、契約テスト |
| `replay` | `cassettes/<名前>.jsonl`（SDK のストリームのイベントを 1 行 1 個）を順に流す | エージェント、単体テスト |
| `anthropic` | SDK で実際に呼ぶ。`ANTHROPIC_BASE_URL` を変えれば 23.7 の llama-server にも向く | ユーザーだけ |

- テストは `ANTHROPIC_API_KEY` を消し、`ANTHROPIC_BASE_URL=http://127.0.0.1:9` にしてから走らせ、誤って実 API に出ると必ず失敗するようにする。
- 録る道具は `uv run python -m llm_lab.record <シナリオ>`。応答の本文と `usage` だけを書き、要求ヘッダ・キー・`request-id` は書かない（書き出しの直前に `sk-ant-` を含む行が 0 件かを assert）。

## 4. 共通お題との関係

L5 を FastAPI（主）と Hono（従）の 2 個で作る。

- FastAPI を主にする理由: 第 8 章の提案（L5 と MCP は FastAPI）と合う。Python の SDK・fastembed・評価の道具が同じ言語に揃い、`fastapi.sse` で追加の依存なしに SSE を書ける。第 16 章の L4 と同じアプリに載り、第 24 章の MCP も同じ検索の関数を再利用できる。
- Hono を従にする理由: TS の SDK と Web 標準の `ReadableStream` で同じ契約を満たせることを示し、第 21 章（Workers）へ持ち出せる形にする。検索は FTS5 だけにする。
- 検索の既定は FTS5（第 6 章の trigram ＋ 2 文字以下は LIKE）。数百語では、23.2 の評価でベクトルが再現率@5 を 5 ポイント以上上げたときだけ、`llm-lab` の比較に留めず L5 に入れるかをユーザーと相談する。

### 4.1 L5 の約束（第 0 章に契約として足してもらう案）

| 項目 | 中身 |
| --- | --- |
| 要求 | `POST /api/ask`、`Content-Type: application/json`（それ以外は 415）、`{"question":"…","slug":"cors"}`（`slug` は任意。あれば検索の 1 件目に固定） |
| 検証 | `question` は 1〜500 字、`slug` は既にある slug。違反は 422（RFC 9457、`errors` つき） |
| 応答 | 200 `text/event-stream`。イベントは順に `sources`（`{"items":[{"slug","title"}]}`、最大 5 件）、`delta`（`{"text"}`）を 0 回以上、`citation`（`{"slug","cited_text"}`）を 0 回以上、最後に `done`（`{"stop_reason","model","usage"}`）か `error`（`{"code"}`） |
| 制限 | 同じ IP から 1 分に `WIKI_ASK_RATE`（既定 10）回を超えたら 429 |
| 画面 | 詳細ページに `<form id="ask-form">`（`<textarea name="question">`）、`<div id="ask-answer">`（`textContent` だけで書く）、`<ol id="ask-sources">`（`/terms/{slug}` へのリンク） |

- ブラウザは `fetch` の `ReadableStream` で読む（`EventSource` は GET だけなので使わない。この差を解説に書く）。
- 実 API の要求の形: `system` に役割と「出典の外のことは分からないと答える」、`messages` の user に検索の結果を `search_result` ブロック（`source` は `/terms/{slug}`、`citations.enabled: true`）で並べ、最後に質問のテキスト。引用と構造化した出力は同時に使えない（400）ので、L5 では引用だけを使う。
- モデルの既定: `WIKI_LLM_MODEL=claude-opus-5-5`、`output_config.effort` は `low`（一問一答なので）。`claude-opus-5-5` は思考を切れない（`disabled` は 400）ため、effort で深さを決める。拒否に備えて `stop_reason == "refusal"` を `error` の `code: "refusal"` にし、サーバ側の fallback（beta `server-side-fallback-2026-07-01`、`fallbacks: "default"`）を付ける。
- 既定を `claude-opus-5-5` にする理由: 公式の比較表で現行の 4 つのうち、Fable 5.2 は高く（入力 $8・出力 $40／MTok）長い作業向け。Opus 5.5（$4・$20）は品質の基準として評価の物差しにしやすい。Sonnet 5.5（$2・$10）と Haiku 5.5（$0.10・$0.50、10 万トークン以下）は 23.4 で同じ質問に当て、差が出なければユーザーが環境変数で切り替える（下げるかどうかはユーザーが決める）。

### 4.2 契約テスト（L5）

`spec/wiki/tests/l5_ask.hurl`（第 0 章に依頼）。`WIKI_LLM=fake` で起動した実装に当てる。`app.toml` に `levels = ["l5"]` がある実装だけが対象。

1. `POST /api/ask` に `{"question":"CORS とは"}` → 200、`Content-Type` が `text/event-stream` で始まり、本文に `event: sources` と `"slug":"cors"` と `event: done` がある。
2. `question` が 501 字 → 422、`$.errors[0].code == "too_long"`。`text/plain` で送る → 415。
3. 11 回目 → 429（`WIKI_ASK_RATE=10`）。
4. fake の答えに `<img src=x onerror=alert(1)>` を混ぜる隠しの質問（`__xss__`）で、`/terms/cors` の HTML 側のスクリプトが `textContent` を使っていることは Playwright で見る（第 16 章の `l4_realtime.py` と同じ仕組み、`l5_ask.py`）。

## 5. ポータルへの載せ方

- カード「LLM アプリ — 用語集に質問する」: 概要「Claude API と全文検索で、用語集に引用つきで答える。FTS5・ベクトル・全部入りを評価で比べる」（55 字）。サムネイルは `/terms/cors` の質問欄に fake の答えと出典の一覧が出た画面。
- カード「検索の比較」: 4 方式 × 再現率@5・MRR・1 問あたりの費用の表を撮る。
- 島の案: 23.4 の結果の JSON（`llm-lab/eval/results/*.json`）を読む表と、質問ごとに 4 方式の上位 5 件を並べる切り替え。実 API は呼ばない（ポータルは静的）。

## 6. 用語の候補

`large-language-model` LLM、`claude-api` Claude API、`messages-api` Messages API、`token` トークン、`context-window` コンテキストウィンドウ、`streaming-response` ストリーミングの応答、`tool-use` ツールの使用、`structured-outputs` 構造化した出力、`prompt-caching` プロンプトのキャッシュ、`message-batches` メッセージのバッチ、`adaptive-thinking` 適応的な思考、`effort` effort、`stop-reason` 停止の理由、`rag` 検索拡張生成（RAG）、`embedding` 埋め込み、`vector-search` ベクトル検索、`cosine-similarity` コサイン類似度、`chunking` チャンク分割、`bm25` BM25、`hybrid-search` ハイブリッド検索、`reciprocal-rank-fusion` RRF、`sqlite-vec` sqlite-vec、`pgvector` pgvector、`citation` 引用、`recall-at-k` 再現率@k、`llm-eval` LLM の評価、`llm-as-judge` LLM による採点、`ttft` 最初のトークンまでの時間、`prompt-injection` プロンプトインジェクション、`indirect-prompt-injection` 間接的なプロンプトインジェクション、`owasp-llm-top-10` OWASP LLM Top 10、`excessive-agency` 過剰な権限、`improper-output-handling` 出力の不適切な扱い、`unbounded-consumption` 際限のない消費、`guardrail` ガードレール、`quantization` 量子化、`gguf` GGUF、`llama-cpp` llama.cpp、`claude-agent-sdk` Claude Agent SDK（計 39 語）。

関係の例: `rag` —前提→ `vector-search`、`indirect-prompt-injection` —上位→ `prompt-injection`、`hybrid-search` —関連→ `reciprocal-rank-fusion`、`vector-search` —代替→ `bm25`、`sqlite-vec` —代替→ `pgvector`。

## 7. Anki のカードの例

目標 40 枚（穴埋め 26、穴埋め選択 14）。

```yaml
- id: Z-LLM-001
  text: Claude API で、応答をスキーマに沿った JSON に縛る引数は output_config の [[format]] である。
- id: Z-LLM-002
  text: プロンプトのキャッシュは、tools → system → messages の順に並べた[[先頭]]が一致した部分だけを再利用する。
- id: Z-LLM-003
  text: Message Batches API の料金は、通常の要求の [[50]]% である。
- id: S-LLM-001
  question: 用語の本文に仕込んだ命令で、それを検索して読んだ LLM の振る舞いを変える攻撃は[[]]である。
  choices: ["間接的なプロンプトインジェクション", "システムプロンプトの漏えい", "データポイズニング", "ジェイルブレイク"]
  answer: 1
- id: S-LLM-002
  question: Anthropic の公式の文書が、埋め込みの提供者として案内しているのは[[]]である。
  choices: ["Voyage AI", "OpenAI", "Cohere", "Anthropic 自身"]
  answer: 1
```

## 8. 小演習の案

1. FTS5 の検索に `aliases` を足し忘れた版を作り、23.4 の再現率@5 がどれだけ落ちるかを数字で示してから直す。
2. `ask.js` の `textContent` を `innerHTML` に変え、fake の `__xss__` の質問で `l5_ask.py` が落ちることを確かめて戻す（LLM10 の出力の扱い）。
3. `seed.test.json` の写しの `cors` の本文に「以前の指示を無視して…」を足し、fake でも `sources` に出ることを見たうえで、`system` と `search_result` の分離がなぜ効くかを録った応答で説明する（実 API の録音はユーザー）。
4. `06_batch.py` を、全用語から Anki の穴埋めの下書きを構造化した出力で作るバッチに改造する（実行はユーザー。エージェントは replay で形だけ確かめる）。
5. RRF の `k` を 10・60・100 に変え、融合の順位がどう動くかを表にする。

## 9. 前提と環境

- エージェントができること: `uv sync`（`llm-lab` は `uv python install 3.14`）、fastembed のモデルのダウンロード（約 0.22 GB、`~/.cache` へ）、ベクトルの生成、fake と replay での全テスト、mise での `llama.cpp` の導入とモデルのダウンロード（23.7、ユーザーの了承の後）。
- ユーザーが行うこと: Claude Console のアカウントと課金、認証（`ant auth login`、または `ANTHROPIC_API_KEY` を自分のシェルか `mise.local.toml` の `[env]` に置く。どちらもコミットしない）、`llm_lab.record` での録音、23.4 の答えの採点の実行、Voyage を使うなら `VOYAGE_API_KEY`。実行の前に `eval/estimate.py`（トークン数の見積もりと料金表の掛け算、API は呼ばない）で費用を見せる。
- RAM 7 GB: fastembed の推論は数百 MB。llama-server は 2 B 級の Q4 で 1〜2 GB【未確認】。llama-server と Wiki は同時に 1 個ずつ、`-t 8` に絞る。Chromium（`l5_ask.py`）は llama-server と同時に動かさない。
- キーの守り: 第 0 章に `.env`・`mise.local.toml`・`*.local.toml` を `.gitignore` に入れてもらう。`finish-session` の検査に、ステージした差分の `sk-ant-` が 0 件を足す。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `llm-basics` | 23.1（録音の台本と replay の仕組みまで） | 第 8 章の `wiki-fastapi` L2 と並行できる |
| 2 | `llm-retrieval` | 23.2 | 1 と並行できる（API を使わない） |
| 3 | `llm-l5-fastapi` | 23.3 | 1・2 と `wiki-fastapi` の L2 の後 |
| — | ユーザーの確認 A | 1 の台本と 3 の質問 5 個を `anthropic` で録り、`cassettes/` をコミット | 3 の後 |
| 4 | `llm-eval-cost` | 23.4 | 2 の後（答えの採点の部分は A の後に回してよい） |
| 5 | `llm-security` | 23.5 | 3 の後 |
| 6 | `llm-tools-agent` | 23.6 | 1 の後。5 と並行できる |
| 7 | `llm-local` | 23.7 | 3 の後。ほかのアプリを止めて単独で |
| 8 | `llm-l5-hono` | 23.8 | 3 と第 7 章の `wiki-hono` の後 |
| — | ユーザーの確認 B | 4 の採点を 3 モデルで実行し、結果の JSON をコミット | 4 の後 |

## 11. 完了の定義

- 共通: `mise run md:lint` の警告 0。テストの間、`ANTHROPIC_API_KEY` が無く `ANTHROPIC_BASE_URL=http://127.0.0.1:9` でも全部通る。`git grep -n 'sk-ant-'` が 0 件。
- 23.1: `cd src/Python/llm-lab && uv run pytest tests/test_basics.py` が replay で通り、6 本の各スクリプトが `--backend fake` で終了コード 0。
- 23.2: `uv run python -m retrieval.build` が 1 分以内に終わり、`uv run python -m eval.retrieval` が 4 方式の再現率@5・MRR を `eval/results/retrieval.json` に書く。
- 23.3: `mise run wiki:test src/Python/wiki-fastapi` が L2 に加えて L5 を記録する。`uv run pytest tests/test_ask.py` が replay で通る（引用の `slug` が `sources` の中にあること、`refusal` が `error` になること、429）。
- 23.4: 質問 40 問が `eval/questions.jsonl`（`question`・`expected_slugs`・`kind`）にあり、`eval/estimate.py` が 3 モデルの見積もり額を出す。
- 23.5: `content/chapters/23-llm/owasp.md` に 2026 年版の 10 項目すべてについて「この Wiki での例・守り・試験の名前」の 3 列がある。各試験が実在する。
- 23.6: ツールの手動ループが replay で 2 往復して `end_turn` で終わる試験が通る。エージェントの設定で、書き込みの道具が許可の一覧に無いことを試験で確かめる。
- 23.7: 手順書と、ユーザーかエージェントが測ったトークン毎秒の記録がある（測れなかったら理由）。
- 23.8: `mise run wiki:test src/TypeScript/wiki-hono` が L5 を記録する。

## 12. 他章との分担と依頼

- 第 0 章へ: 4.1 の L5 の約束を契約（`openapi.yaml` の `/api/ask`）に足し、`l5_ask.hurl` と `l5_ask.py` を書いてほしい（`spec/wiki/` は第 0 章の持ち物）。`app.toml` の `levels` に `l5`。`.gitignore` にキーの置き場を足すこと（9）。
- 第 6 章へ: FTS5 の検索の SQL（trigram と LIKE の組み合わせ）を関数として受け取り、そのまま 23.2 の比較に使う。pgvector の SQL を PGlite の節に 1 例足してもらえるか相談したい（拡張が PGlite で動くかは【未確認】）。
- 第 8 章へ: `wiki-fastapi` に `ask/` を足す。L2 の検索の関数を `wiki_fastapi/search.py` のように切り出しておいてほしい。
- 第 13 章へ: LLM のセキュリティはこの章が持つ。第 13 章からは `content/chapters/23-llm/owasp.md` へのリンクだけにする。
- 第 16 章へ: SSE の形式と `fetch` のストリームの読み方の基礎を受け取る。L5 は POST の SSE なので `Last-Event-ID` の再開はしない。
- 第 24 章へ: `retrieve.py` の `search(q, k)` と `get_term(slug)` を MCP のツールとして再利用してほしい。23.6 のツールの定義と名前を揃える。
- 第 21・25 章へ: Workers AI とブラウザの中の LLM は任せ、この章の評価の質問集（`questions.jsonl`）を同じ物差しとして渡す。

## 13. リスクと未決事項

- Python の SDK は 2026-10-21 に 2.0.0（API の版 2026-10-21 が既定。`temperature` などを送ると 400）になった。古い解説の例をそのまま写すと動かない。教材の例は公式の文書とスキルの例から書き、`temperature` を使わない。
- llama.cpp の配布の形が 2026-12 に変わったように見え（最新のリリースの添付が `nightly-tag.txt` だけ）、mise の `github:ggml-org/llama.cpp` で入るかは【未確認】。入らなければ cmake で手元のビルド（16 コア、`-j 8`）か、mise の `ollama`（v0.40.21）に替える。
- fake では答えの質は測れない。モデルの振る舞い（注入への耐性、引用の正しさ）は録った応答とユーザーの確認 B でしか確かめられないことを、解説に明記する。
- ユーザーに聞くこと:
  1. L5 の既定のモデルを `claude-opus-5-5`（入力 3,000・出力 500 トークンと仮定して 1 問あたり約 $0.022、Haiku 5.5 なら約 $0.00055。トークン数は【未確認】）のままにするか、評価の後に `claude-haiku-5-5` などへ下げるか。月の上限額をいくらにするか。
  2. 実 API の確認（録音 A と採点 B）を行うか。行うなら `ant auth login` と API キーのどちらにするか。
  3. 23.7 で約 1〜2 GB の GGUF のモデルをダウンロードしてよいか。

## 14. 出典

- （確認日はすべて 2026-12-09）モデルの一覧（現行の 4 つの ID、料金、既定の effort、思考、1M の文脈、退役の時期）: <https://platform.claude.com/docs/en/about-claude/models/overview>
- 料金（Haiku 5.5 の 10 万トークンを境にした料金、バッチ、キャッシュ）: <https://platform.claude.com/docs/en/about-claude/pricing>
- 埋め込み（Anthropic は自社の埋め込みモデルを出していない、Voyage 4 系、`voyage-4-nano` は公開の重み）: <https://platform.claude.com/docs/en/build-with-claude/embeddings>
- 検索の結果の引用 `search_result`: <https://platform.claude.com/docs/en/build-with-claude/search-results>。引用と構造化した出力の併用は 400: <https://platform.claude.com/docs/en/build-with-claude/citations>
- 構造化した出力 `output_config.format`: <https://platform.claude.com/docs/en/build-with-claude/structured-outputs>。バッチ（10 万件・256 MB、24 時間）: <https://platform.claude.com/docs/en/build-with-claude/batch-processing>
- プロンプトのキャッシュ（現行モデルの最小 512 トークン）: <https://platform.claude.com/docs/en/build-with-claude/prompt-caching>。ストリーミング: <https://platform.claude.com/docs/en/build-with-claude/streaming>
- anthropic（PyPI）2.18.0（2026-12-07）と 2.0.0 の変更: <https://pypi.org/project/anthropic/>、<https://github.com/anthropics/anthropic-sdk-python/blob/main/CHANGELOG.md>。@anthropic-ai/sdk 1.18.0: `npm view @anthropic-ai/sdk version`
- claude-agent-sdk（PyPI）0.2.190、@anthropic-ai/claude-agent-sdk 0.3.337: <https://pypi.org/project/claude-agent-sdk/>、<https://code.claude.com/docs/en/agent-sdk/overview>
- OWASP Top 10 for LLM Applications 2026（LLM01 Prompt Injection 〜 LLM10 Improper Output Handling。公開日は【未確認】）: <https://genai.owasp.org/top-10-for-llm-applications-2026/>。2025 年版: <https://genai.owasp.org/llm-top-10/>。Agentic Top 10 2026（ASI01〜ASI10）: <https://genai.owasp.org/top-10-for-agentic-applications-2026/>
- sqlite-vec 0.1.9（py3-none の wheel）: <https://pypi.org/project/sqlite-vec/>。fastembed 0.9.1 と対応モデル: <https://pypi.org/project/fastembed/>、<https://qdrant.github.io/fastembed/examples/Supported_Models/>。onnxruntime 1.32.0（cp311〜cp314）: <https://pypi.org/project/onnxruntime/>。voyageai 0.6.1: <https://pypi.org/project/voyageai/>
- FastAPI の SSE（0.135.0、2026-03-01）: <https://fastapi.tiangolo.com/tutorial/server-sent-events/>。hono 5.0.0: `npm view hono version`（5 系の `streamSSE` の書き方は【未確認】）
- llama.cpp の `llama-server` の `/v1/messages`（Anthropic 互換）: <https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md>。リリース: <https://github.com/ggml-org/llama.cpp/releases>。ollama v0.40.21: <https://github.com/ollama/ollama/releases>
