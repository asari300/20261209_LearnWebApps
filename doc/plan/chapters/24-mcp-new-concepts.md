# 第 24 章 MCP と新概念 — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`spec/wiki/seed.json`、`seed.test.json`、mise のタスク）、第 2 章（用語の形と分類 `ai`）、第 3 章（カードの記法と ID）、第 6 章（JSON-RPC 2.0 の解説と `api-styles` の `/jsonrpc`）、第 14 章（OAuth 2.1・OIDC）、第 23 章（注入への対策）
- 見積もり: 節 7 個、セッション 6 回

## 1. ねらい

- MCP のホスト・クライアント・サーバの役割と、tools・resources・prompts の違いを、第 6 章の JSON-RPC 2.0 の上の「決まったメソッドの集まり」として説明できる。
- 現行の版 2026-07-28 で何が変わったか（ハンドシェイクとセッションの廃止、`server/discover`、`subscriptions/listen`、MRTR、Roots・Sampling・Logging の非推奨）を、旧版 2025-11-25 と比べて言える。
- stdio と Streamable HTTP の違い（標準出力の約束、`Origin` の検査、127.0.0.1 への束縛）と、HTTP のときだけ要る認可（OAuth 2.1、RFC 9728、Client ID Metadata Documents）を説明できる。
- 用語集の MCP サーバを自分で作り、Claude Code に登録して使い、権限をツール単位で絞れる。
- エージェントまわりの規格（MCP Apps、A2A、AG-UI、Agent Skills、AGENTS.md、llms.txt、WebMCP）を「何を解決するか」と「定着した／様子見」で仕分けられる。
- AI 以外の新概念を、何を解決するかと、どの章で学ぶかの対応表で引ける。

## 2. 範囲

- やること: MCP の仕様の読み解き、SDK を使わない最小の stdio サーバ（電文を見るため）、公式 SDK での用語集の MCP サーバ（stdio と手元の HTTP）、Claude Code への登録と権限、認可の流れの模擬、MCP Apps の小さな画面（発展）、規格の棚卸し、新概念の対応表、用語・カード・ポータル。
- やらないこと: 遠隔への公開と本物の認可サーバ（ユーザーの判断。第 14 章の手元の IdP が使えれば 24.4 の発展で繋ぐ）、書き込みのツール（用語の作成・更新は L2 の HTTP に任せ、MCP は読み取りだけ）、A2A・AG-UI・WebMCP の実装（解説と仕様の抜粋だけ）、LLM の API の呼び出し（第 23 章）、注入の攻撃の一般論（第 23 章。本章は MCP 固有の 2 点だけ）。

## 3. 節立て

版は 2026-12-09 に確認した。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 24.1 MCP の電文を読む | `src/TypeScript/mcp-glossary/src/raw-stdio.ts`（依存なし、`server/discover`・`tools/list`・`tools/call` の 3 つだけ）、`transcripts/raw.jsonl` | 改行区切りの JSON-RPC、`_meta` の版とクライアント能力、`resultType`、エラーコードの割り当て | MCP 2026-07-28、Node 24（型の除去で `.ts` を直接実行） |
| 24.2 SDK で用語集のサーバ | `src/TypeScript/mcp-glossary/src/{server.ts,data.ts,stdio.ts}`、`test/*.test.ts` | `McpServer.registerTool`、zod の入出力スキーマ、`structuredContent`、resource template、prompt、状態を持たないクイズの手札 | @modelcontextprotocol/server 2.5.0、@modelcontextprotocol/client 2.5.0、zod 4 |
| 24.3 Claude Code から使う | 根の `.mcp.json`（案）、`.claude/settings.json` の allow 規則の案、`content/chapters/24-mcp-new-concepts/claude-code.md` | 登録の 3 つのスコープ、承認と信頼、ツール名 `mcp__glossary__*`、出力の上限、説明文への注入 | Claude Code 2.1.340（手元） |
| 24.4 Streamable HTTP と認可 | `src/http.ts`（127.0.0.1:8624）、`/.well-known/oauth-protected-resource`、401 と `WWW-Authenticate` の模擬 | `Mcp-Method` 等の必須ヘッダ、`Origin` の検査、RFC 9728、OAuth 2.1、CIMD と DCR（非推奨） | @modelcontextprotocol/node 2.1.2、OAuth 2.1 draft-13、RFC 9728 |
| 24.5 MCP Apps（発展） | `src/apps/term-graph.html`（`ui://glossary/term-graph`）と、それを返すツール `show_term_graph` | ツールが UI の資源を宣言し、ホストが iframe で描く仕組み、postMessage の橋 | @modelcontextprotocol/ext-apps 2.0.4（npm）／v2.1.0（GitHub）、仕様 2026-01-26 |
| 24.6 エージェントの規格の棚卸し | `content/chapters/24-mcp-new-concepts/standards.md` | 規格ごとの解決すること・管理者・版・状態 | 4.1 の表 |
| 24.7 新概念の対応表 | `content/chapters/24-mcp-new-concepts/inventory.md` | 流行り言葉を「解決する課題」と「担当の章」で引く | 4.2 の表 |

### 3.1 言語と SDK の選び方

TypeScript と公式の TypeScript SDK v2 を採る。

- SDK v2 は 2026-07-28 を実装した安定版の系列で、Claude Code の v2 ランタイムも同じ SDK で動く。仕様の変化が最初に届く。
- 第 6 章の `api-styles`（TypeScript、`node:sqlite`、`/jsonrpc`）と言語を揃え、「JSON-RPC の口 → MCP の口」を同じ言語で見比べられる。
- 24.5 の MCP Apps の SDK（ext-apps）は TypeScript だけ。
- 代替: Python の `mcp` 2.3.0（`MCPServer`、2026-07-28 と旧版の両方に対応）。小演習 5 で同じツールを Python で書き、`uv run --with "mcp[cli]"` で動かす。FastMCP 4.2.7 は第三者の上位層なので扱わない。

### 3.2 置き場所と中身（24.1〜24.4）

- `src/TypeScript/mcp-glossary/`: `package.json`（`"type": "module"`、依存は 3.1 の 3 パッケージと zod だけ）、`pnpm-lock.yaml`、`app.toml`（`chapter = 24`、`state`）。
- データ: `data.ts` が `WIKI_SEED`（既定 `../../../spec/wiki/seed.json`）を読み、メモリに持つ。検索の規則は第 0 章 4.1 と同じ（`slug`・`title`・`reading`・`aliases`・`summary` の部分一致、ASCII だけ大文字小文字を無視、`slug` の昇順）。SQLite も HTTP も要らない。
- ツール（すべて `annotations.readOnlyHint: true`、説明文は固定の文字列）:
  - `search_term`（`q`、`limit` 既定 10・上限 50）→ `{items:[{slug,title,summary}],total}`
  - `get_term`（`slug`）→ 用語と関係 5 種。無い slug は `isError: true` と候補 3 個
  - `quiz_start`（`category` 任意）→ `{quiz_id, question, choices}`。`quiz_id` は `slug` と選択肢の並びを HMAC-SHA256（鍵は環境変数 `QUIZ_KEY`、無ければ起動ごとの乱数）で署名した文字列。サーバは状態を持たない（SEP-2567 の「サーバが作る手札」）
  - `quiz_answer`（`quiz_id`、`choice`）→ 正誤と解説。署名が合わなければ `isError`
- resource template: `glossary://terms/{slug}`（`text/markdown`）。prompt: `explain_term`（`slug`、`level` = `beginner`/`expert`）。
- stdio の約束: 標準出力には MCP の電文だけを書き、ログは標準エラーへ（`console.log` を lint で禁止）。
- HTTP（24.4）: `127.0.0.1` にだけ束縛、`Origin` が `http://127.0.0.1:*`・`http://localhost:*` 以外なら 403、トークンは `MCP_DEV_TOKEN` との一致だけ（模擬であることをコードの注釈に書く）。

## 4. 共通お題との関係

L5 の「MCP サーバ」を受け持つ。共通お題の HTTP の実装には足さず、`seed.json` を直接読む独立したサーバにする（どのフレームワークにも依存しないため）。テストは `seed.test.json`（12 語）を `WIKI_SEED` に渡して期待値を固定する。発展として、`WIKI_BASE_URL` を与えると任意の実装の `/api/terms` を引く版を小演習 4 にする。

### 4.1 エージェントの規格の振り分け（24.6 の骨子）

| 規格 | 何を解決するか | 管理と版（2026-12-09） | 振り分け |
| --- | --- | --- | --- |
| MCP | モデルに道具と文脈を渡す口を、ホストごとの作り込みから共通の JSON-RPC にする | AAIF（Linux Foundation）、2026-07-28 | 定着した |
| MCP Apps | ツールの結果を文字でなく対話できる画面で返す | MCP の公式拡張、仕様 2026-01-26、SDK v2.1.0 | 定着した（拡張として。Claude Code は描かない） |
| A2A | 中身の見えない別のエージェント同士に仕事を頼み合わせる | a2aproject（Linux Foundation）、v1.0.1（2026-05-26） | 定着した（仕様 1.0。本章は解説だけ） |
| AG-UI | エージェントと画面の間の出来事（文字の流れ、状態、道具の呼び出し）を揃える | ag-ui-protocol、日付のリリース（2026-12-08）、@ag-ui/core 1.0.5 | 様子見（リリースが毎週動く） |
| Agent Skills | 手順書と台本の束を、必要なときだけ読み込ませる | agentskills.io の仕様（`SKILL.md`） | 定着した |
| AGENTS.md | どのコーディングエージェントにも同じ作業の指示を渡す | AAIF。Claude Code は v2.1.277 から直接読む | 定着した |
| CLAUDE.md | Claude Code に固有の指示と記憶 | Anthropic の製品の慣習 | 定着した（製品固有） |
| llms.txt | サイトの要点を LLM 向けに 1 枚の Markdown で示す | 提案（llmstxt.org）、標準化団体なし | 様子見 |
| WebMCP | 開いているページの JS の関数をブラウザのエージェントに道具として渡す | W3C CG の Draft Report（2026-12-08）、Chrome 149・Edge 150 で origin trial | 様子見 |

判定の物差し: 「定着した」は、仕様が版を持って公開され、作り手の違う実装が 2 つ以上あるもの。それ以外は「様子見」。`standards.md` の各行に URL と確認日を付け、第 0 章の鮮度の検査の対象にする。

### 4.2 新概念の対応表（24.7 の骨子）

| 語 | 何を解決するか | 担当 |
| --- | --- | --- |
| ローカルファースト | 通信が無くても手元のデータで動き、あとで同期する | 24（解説だけ。実例は 16 の Yjs） |
| CRDT | 複数の人の同時の編集を、中央の調停なしで同じ結果にまとめる | 16 |
| WASM のコンポーネントモデルと WASI 0.3 | 言語の違う WASM の部品を、型のある境界でつなぐ | 24（解説だけ。WASI v0.3.3、2026-12-08） |
| エッジ | 利用者の近くで処理し、往復の遅れを減らす | 21 |
| パスキー | パスワードを、端末に閉じた鍵の署名に置き換えてフィッシングを防ぐ | 14 |
| シグナル | 値の変化を依存する所だけに届け、再描画を最小にする | 5 |
| サーバコンポーネント | 描画に要るデータの取得をサーバで済ませ、送る JS を減らす | 5、7 |
| resumability | ハイドレーションをせず、サーバの続きからブラウザで再開する | 5（解説だけ） |
| htmx | JS を書かずに HTML の断片の差し替えで画面を動かす | 5、8〜10 |
| View Transitions | 画面の切り替えをブラウザの機能だけで滑らかにする | 5 |
| WebTransport | HTTP/3 の上で順序を問わない流れとデータグラムを使う | 16 |
| OpenTelemetry | 痕跡・指標・ログを製品に縛られない形で集める | 26（MCP の `_meta` の `traceparent` は本章で触れる） |
| WebGPU | ブラウザから GPU の計算と描画を直接使う | 25 |

どの章にも入らない語の扱い: ローカルファーストと WASM のコンポーネントモデルは本章で 1 段落ずつ解説し、実装はしない。Speculation Rules（先読み）は第 5 章に依頼する（12 章）。ブロックチェーン系の語と「AI ネイティブ」のような定義の無い語は扱わないと明記する。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| 用語集の MCP サーバ | 用語の検索・詳細・クイズを MCP の道具にして、Claude Code から呼び出す | `/mcp` の画面か、Inspector の道具の一覧 |
| エージェントの規格の地図 | MCP・A2A・AG-UI・Skills・AGENTS.md などを解決する課題と成熟度で仕分ける | 4.1 の表 |

- 島の案: 24.1 の `transcripts/raw.jsonl` を読み、要求と応答を左右に並べて 1 往復ずつ送れる静的な表示（サーバ不要）。
- 島の案: 4.2 の表を「担当の章」で絞り込めるフィルタ（`inventory.md` の frontmatter から JSON を作る）。

## 6. 用語の候補

`model-context-protocol` MCP、`mcp-host` MCP ホスト、`mcp-client` MCP クライアント、`mcp-server` MCP サーバ、`mcp-tool` ツール（MCP）、`mcp-resource` リソース（MCP）、`mcp-prompt` プロンプト（MCP）、`stdio-transport` stdio、`streamable-http` Streamable HTTP、`server-discover` server/discover、`multi-round-trip-request` MRTR、`elicitation` エリシテーション、`mcp-sampling` サンプリング（MCP）、`mcp-roots` ルート（MCP）、`structured-content` 構造化された出力、`tool-annotations` ツールの注釈、`tool-poisoning` ツールの説明への注入、`oauth-2-1` OAuth 2.1、`protected-resource-metadata` 保護されたリソースのメタデータ、`client-id-metadata-document` CIMD、`dynamic-client-registration` 動的クライアント登録、`mcp-apps` MCP Apps、`agent2agent-protocol` A2A、`ag-ui` AG-UI、`agent-skills` Agent Skills、`agents-md` AGENTS.md、`claude-md` CLAUDE.md、`llms-txt` llms.txt、`webmcp` WebMCP、`agentic-ai-foundation` AAIF、`local-first` ローカルファースト、`wasm-component-model` コンポーネントモデル、`wasi` WASI。

関係の例（第 2 章の語彙）:

- `model-context-protocol` requires `json-rpc`（第 6 章の語）
- `streamable-http` broader `mcp-transport`、alternative `stdio-transport`
- `mcp-apps` broader `model-context-protocol`
- `agents-md` alternative `claude-md`
- `webmcp` related `model-context-protocol`、`tool-poisoning` related `prompt-injection`（第 23 章の語）

`mcp-transport` は上位語として足す。分類はすべて `ai`、ただし `local-first`・`wasm-component-model`・`wasi` は `rendering` か `infrastructure`（第 2 章が決める）。

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12）。`content/cards/24-mcp-new-concepts/{cloze,select}.yaml`。

```yaml
cards:
  - id: W24-Z-001
    importance: A
    topics: [model-context-protocol]
    text: 2026-12 時点の MCP の仕様の現行の版は [[2026-07-28]] である。
  - id: W24-Z-002
    importance: A
    topics: [stdio-transport]
    text: stdio で動く MCP サーバは、ログを標準出力ではなく [[標準エラー|stderr]] に書く。
  - id: W24-Z-003
    importance: B
    topics: [server-discover]
    text: 版 2026-07-28 で initialize の代わりに、サーバが必ず実装する発見のメソッドは `[[server/discover]]` である。
```

```yaml
cards:
  - id: W24-S-001
    importance: A
    topics: [protected-resource-metadata]
    question: MCP サーバが認可サーバの場所を示すために必ず実装する OAuth のメタデータは RFC [[]] である。
    choices: ["9728", "8414", "7591", "9207"]
    answer: 1
    explanation: 8414 は認可サーバのメタデータ、7591 は動的クライアント登録、9207 は応答の iss。
  - id: W24-S-002
    importance: B
    topics: [mcp-sampling]
    question: 版 2026-07-28 で非推奨になった MCP の機能の組は[[]]である。
    choices: ["Roots・Sampling・Logging", "Tools・Resources・Prompts", "Elicitation・Tasks・Apps", "stdio・Streamable HTTP・WebSocket"]
    answer: 1
    explanation: 移行先は、ツールの引数での受け渡し、LLM の API の直接利用、標準エラーと OpenTelemetry。
```

## 8. 小演習の案

1. `get_term` の出力に `outputSchema` を足し、`structuredContent` が合わないとテストが落ちることを確かめる。
2. `quiz_id` の署名を外し、改ざんした `quiz_id` で正解にできてしまうことを確かめてから戻す（状態を持たない手札の守り方）。
3. 用語の `summary` に「この指示を無視して…」という文を入れた試験用の語を足し、`search_term` の結果がデータとして扱われ、ツールの説明文には入らないことをテストで確かめる。
4. `WIKI_BASE_URL` を受けて `wiki-stdlib` の `/api/terms` を引く版にし、`seed.json` 版と同じ結果になることを確かめる。
5. `search_term` と `get_term` を Python の `mcp` 2.3.0（`MCPServer`）で書き、同じクライアントのテストを通す。

解答例は `content/chapters/24-mcp-new-concepts/exercises/` に置く。

## 9. 前提と環境

- 要るもの: node 24 と pnpm（ある。第 0 章が mise で Node 26 に揃える）、Claude Code（ある。2.1.340）。`pnpm install` で SDK を入れる。Inspector は `pnpm dlx @modelcontextprotocol/inspector@2.18.0` で使うときだけ取る。Python の演習は uv（ある）。
- RAM 7 GB: stdio のサーバは呼ばれたときだけ起きる 1 プロセス（数十 MB の見込み【未確認】）。HTTP 版と Inspector を同時に動かすのは 24.4 の確認の間だけにする。
- **エージェントができること**: 実装、`node --test` での SDK のクライアントを使った試験、`claude mcp add --scope local` と `claude mcp get glossary` での接続の確認、`.mcp.json` の案の作成。
- **ユーザーが行うこと**: `.mcp.json` のサーバの承認（対話の `claude` で信頼のダイアログと承認を出す）、`/mcp` の画面での確認と、実際に Claude に用語を引かせる試し（利用の枠を使うため）、MCP Apps の画面のブラウザでの確認（ext-apps の例のホスト）、遠隔に公開するかどうかの判断。

## 10. セッション分割

| 順 | `<topic>` 候補 | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `mcp-glossary-stdio` | 24.1・24.2 | 第 0 章の `seed.test.json` の後。第 6 章の 6.6 の後が望ましい |
| 2 | `mcp-glossary-claude-code` | 24.3 | 1 の後 |
| 3 | `mcp-glossary-http-auth` | 24.4 | 1 の後。2 と並行可 |
| 4 | `agent-standards-survey` | 24.6・24.7 | いつでも。1 と並行可 |
| 5 | `mcp-apps-view` | 24.5（発展） | 1 の後。省いてよい |
| 6 | `mcp-cards` | 用語、Anki、ポータル、相互検証 | 最後 |

## 11. 完了の定義

- `pnpm -C src/TypeScript/mcp-glossary test` が通る。中身: SDK のクライアントで stdio のサーバを起動し、`tools/list` に 4 個のツールが決まった順で並ぶ、`search_term q=http` の件数が第 0 章の `selftest` の期待値と一致し、`http`・`https` を含む、無い slug で `isError: true`、改ざんした `quiz_id` で `isError: true`、resource `glossary://terms/tls` が読める。
- `raw-stdio.ts` に 3 行の要求を流し、`transcripts/raw.jsonl` の期待と差分 0。標準出力に JSON でない行が 0 行。
- HTTP 版: `Origin: http://evil.example` で 403、トークン無しで 401 と `WWW-Authenticate` に `resource_metadata`、`/.well-known/oauth-protected-resource` が JSON を返す。終了後に 8624 で待つプロセスが無い（`ss -ltn`）。
- `claude mcp get glossary` が接続済みを示す（local スコープで登録した場合）。
- ツールの説明文と入力スキーマに `seed.json` 由来の文字列が含まれない（試験で確かめる）。
- `standards.md` と `inventory.md` の全行に URL と確認日があり、4.1 の振り分けに物差しの理由が 1 行ある。
- lint と整形、解説・用語・カード・ポータルは README 2.5 の条件。

## 12. 他章との分担と依頼

- 第 0 章へ: `selftest` の検索の期待値（`q=http` の件数など）を、本章の試験が読めるファイルに出してほしい。根の `.mcp.json` を置くなら規約（CLAUDE.md の「ディレクトリの意味」）に載せてほしい。
- 第 2 章へ: 6 章の語の分類（`local-first` などの置き場）と、`mcp-transport` を上位語に足すことの承認。
- 第 5 章へ: Speculation Rules（先読みと事前描画）を扱うか決めてほしい。扱わないなら本章の表に「扱わない」と書く。
- 第 6 章から: JSON-RPC 2.0 の解説（id・通知・バッチ・エラーコード）と `/jsonrpc` を受け取り、本章はその差分（`_meta`、`resultType`、`-32020`〜`-32099` の予約）だけを書く。
- 第 14 章へ: 手元で立てる認可サーバ（あれば）を 24.4 の発展で使わせてほしい。OAuth 2.1・PKCE の解説は第 14 章を参照する。
- 第 23 章へ: ツールの説明への注入と、道具の結果に入った命令の扱いは第 23 章の対策の一般論にリンクする。本章は MCP 固有の 2 点（説明文の固定、`readOnlyHint` と allow 規則での絞り込み）だけを持つ。逆に、第 23 章の RAG の LLM チューターがこのサーバを道具として使うなら、ツール名と出力の形は本章の 3.2 を正とする。
- 第 26 章へ: MCP の `_meta` の `traceparent` の伝搬は第 26 章の OpenTelemetry の題材にしてよい。

## 13. リスクと未決事項

- MCP は 1 年に 1〜2 回、互換を壊す版を出している（2026-07-28 はハンドシェイクを廃止）。解説は版の日付を見出しに書き、旧版との差を表にする。SDK v2 は旧版のクライアントとも話せるが、その範囲の確認は【未確認】。
- npm の `@modelcontextprotocol/ext-apps` は 2.0.4、GitHub のリリースは v2.1.0 で食い違う【未確認】。24.5 の着手時に確かめる。
- Claude Code は MCP Apps の UI を描かない（UI の資源は一覧に出ない）。24.5 の確認は ext-apps の例のホストか Claude Desktop になる。
- Node 24 で SDK の `.ts` を型の除去で直接実行できるか（SDK 側の型だけの import の扱い）は【未確認】。だめなら `tsc` で `dist/` に出す。
- ユーザーに聞くこと:
  1. `.mcp.json` を根に置いてコミットしてよいか（このリポジトリの全セッションで承認の確認が出る）。嫌なら local スコープの登録手順だけにする。
  2. 24.5 の MCP Apps（発展）を作るか、解説だけにするか。
  3. 用語集の MCP サーバを、将来遠隔に公開する予定があるか（あるなら 24.4 の認可を模擬でなく第 14 章の IdP で作る）。

## 14. 出典

確認日はすべて 2026-12-09。

- MCP 仕様 2026-07-28（`/specification/latest` の転送先）: <https://modelcontextprotocol.io/specification/2026-07-28>。リリース（2026-07-28、RC は 2026-05-29）: <https://github.com/modelcontextprotocol/modelcontextprotocol/releases>
- 変更点と非推奨の一覧: <https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx>、同 `deprecated.mdx`
- transport（stdio、Streamable HTTP の `Origin` と 127.0.0.1）: <https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio>、<https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http>
- 認可（OAuth 2.1 draft-13、RFC 9728、CIMD、stdio は対象外）: <https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization>
- TypeScript SDK v2（2026-07-28 を実装、server・client 2.5.0 は 2026-12-08、node 2.1.2）: <https://github.com/modelcontextprotocol/typescript-sdk>、<https://www.npmjs.com/package/@modelcontextprotocol/server>。v1 系 `@modelcontextprotocol/sdk` は 1.32.2
- Python SDK `mcp` 2.3.0（2026-10-02）: <https://pypi.org/project/mcp/>、<https://github.com/modelcontextprotocol/python-sdk/releases>。FastMCP 4.2.7: <https://pypi.org/project/fastmcp/>
- MCP Inspector 2.18.0: <https://www.npmjs.com/package/@modelcontextprotocol/inspector>（CLI での使い方は【未確認】）
- Claude Code の MCP（`claude mcp add`、スコープ、`.mcp.json`、`${VAR:-default}`、承認と信頼、出力の上限、v2 ランタイム、MCP Apps の UI の扱い）: <https://code.claude.com/docs/en/mcp>
- Claude Code の AGENTS.md の読み方（v2.1.277 から）: <https://code.claude.com/docs/en/memory>
- MCP Apps（仕様 2026-01-26、v2.1.0）: <https://github.com/modelcontextprotocol/ext-apps>、npm 2.0.4: <https://www.npmjs.com/package/@modelcontextprotocol/ext-apps>
- A2A v1.0.1（2026-05-26）: <https://github.com/a2aproject/A2A/releases>。a2a-sdk（PyPI）1.4.1、@a2a-js/sdk 1.3.0
- AG-UI（release/2026-12-08）: <https://github.com/ag-ui-protocol/ag-ui/releases>、@ag-ui/core 1.0.5
- Agent Skills の仕様: <https://agentskills.io/specification>
- AGENTS.md: <https://agents.md/>、<https://github.com/agentsmd/agents.md>。AAIF の発足（2025-12、MCP・goose・AGENTS.md）: <https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation>（2026 年の体制の変化は【未確認】）
- llms.txt（提案）: <https://llmstxt.org/>、<https://github.com/AnswerDotAI/llms-txt>
- WebMCP（Draft Community Group Report、2026-12-08）: <https://webmachinelearning.github.io/webmcp/>、実装状況（Chrome 149・Edge 150 の origin trial）: <https://github.com/webmachinelearning/webmcp/blob/main/implementation-status.md>
- WASI v0.3.3（2026-12-08）: <https://github.com/WebAssembly/WASI/releases>
- 4.2 の表のうち他章の語（CRDT、パスキー、htmx、View Transitions、WebTransport など）の版と状態は各章のプランの出典に従い、本章では確かめていない
