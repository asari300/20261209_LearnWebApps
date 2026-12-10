# S013 `web-proto-minifw`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s013-web-proto-minifw` |
| worktree | `.git-worktree/s013-web-proto-minifw` |
| 章と節 | 第 4 章 4.2 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

生のソケットの上に、ルータとミドルウェアを持つ小さなフレームワーク `handmade/` を作り、共通お題（用語集 Wiki）の L1 までを契約テストで通す。試験、解説 `4-2-mini-framework.md`、観察の出力、用語 5〜8 語。4.3 以降と L2、Anki のカードは範囲外。

スーパーバイザーの裁定（プランとの違い）: (1) 契約テストの L1 に検索が入っているので、検索も実装して L1 を全部通す（検索の小演習は別の題に替える）。(2) 契約が HTML と JSON を URL で分けているので変えず、`Accept` の教材は契約に無い所に置く。(3) データは `WIKI_DB`・`WIKI_SEED` に従い、プランの「メモリ DB」は採らない。

## 決めたこと

- **部品の分け方**: `http`（型・解析・`Accept` の交渉）、`server`（ソケット・接続・応答の書き出し）、`router`、`middleware`、`app`（用語集）。HTTP の文面を知るのは `http` と `server` だけで、ほかは `Request -> Response` の関数。4.1 の `steps/04` の部品は**写して整えた**（`steps/` は import しない。申し送りどおり）。
- **ミドルウェアの形**: `(req, call_next) -> Response`。`chain(list, endpoint)` の先頭が一番外側。順は外側から `access_log` → `catch_errors` → `conditional` → `gzip_response` → `db_session` → `router`。理由: `access_log` を `catch_errors` の外に置かないと、例外が記録を飛ばして 500 が記録に残らない（試験で両方の形を確かめた）。`conditional` を `gzip_response` の外に置くのは、`ETag` を送るバイト列（圧縮のあと）のハッシュにして、符号化ごとに別の強い検証子にするため（RFC 9110 の 8.8.3.3）。
- **コンテンツネゴシエーションの置き場**: 契約に無い `GET /about`（HTML・JSON・text/plain を `Accept` で選ぶ。`Vary: Accept`、406）。契約の URL は変えていない。`/about` は鎖の順と経路の表を返す（教材のコードが自分の姿を見せる）。
- **`ETag`**: 本文の SHA-256 の先頭 20 桁、強い検証子。`If-None-Match` は弱い比較（RFC 9110 の 13.1.2）、`*` と複数候補に対応。304 は `ETag`・`Cache-Control`・`Vary` を繰り返し、`Content-Length` を付けない。`Cache-Control`: 動的な応答は `no-cache`、`wiki.css` は `public, max-age=3600`、`/healthz` は `no-store`。
- **gzip**: `Accept-Encoding` に gzip（q>0）があり、テキスト系で 256 バイト以上のとき。`Vary: Accept-Encoding` は圧縮の対象になりうる応答に常に付ける。`mtime=0` で同じ本文から同じバイト列。`Accept-Encoding` が無ければ圧縮しない（RFC 9110 の 12.5.3 は「どれでも受け付ける」とみなすが、義務は無い）。
- **4.1 の `shortcut:` のうち直したもの**: パーセントエンコーディング（ルータが区間ごとに戻す）、`Content-Length` の同じ値の重複（まとめる。違えば 400）、1 接続あたりの要求数（100）、`Expect: 100-continue`（先に 100 を返す。知らない期待は 417）。直さなかったもの: `chunked` 以外の転送符号化（501）、`/` で始まらない対象（4.4）。
- **`start` は `python3 -m handmade`**（`-I` を付けない）。`-I` は cwd を import の探索に入れず、`handmade` が見つからない。プランの `uv run python -m handmade --port 8004` ではなく、契約の起動の約束（環境変数 `PORT` など）に従った。
- **応答の頭と本文は 1 回の `sendall`**。2 回に分けた最初の版は、L1 の 46 要求が 1787 ミリ秒、まとめたら 39 ミリ秒。原因（Nagle と遅延 ACK）は結果からの推測で、パケットは見ていない。
- **L1 の詳細の削除フォーム**: 契約の L1 が `#delete-form` の `[data-csrf]` を要求する。L2 を作らないので、値 `unused-in-l1` を入れて何も照合しない（`shortcut:` で残した）。
- **用語を 7 語足した**: `routing`、`middleware`、`content-negotiation`、`etag`（ja は ETag、en は Entity tag、別名にエンティティタグ）、`conditional-request`、`cache-control`、`content-encoding`。URL は WebFetch で開いて確かめた（MDN ja 5 件と Express の 2 件、RFC 9110・9111 の該当節）。プランの候補のうち `http-cache`・`gzip`（`content-encoding` の中で扱った）は足していない。定義は 2 文以内の規則に合わせた。
- **プランを直した**（同じコミット）: `doc/plan/chapters/04-web-protocols.md` の 3・4・8・10・11（L1 全部、検索を 4.2 の本体にした、メモリ DB を採らない、`/about`、小演習 2 と 4 を替えた）。

## やったこと

- 足した: `src/Python/wiki-handmade/handmade/`（`__init__`・`__main__`・`http`・`server`・`router`・`middleware`・`app`）、`app.toml`、`schema.sql`・`wiki.css`（`wiki-stdlib` の写し）、`tests/test_handmade.py`（49 件）、`content/chapters/04-web-protocols/4-2-mini-framework.md`、`transcripts/07-router-negotiation.txt`・`08-conditional.txt`・`09-gzip.txt`、`content/glossary/` の 7 語、この作業記録。
- 変えた: `src/Python/wiki-handmade/tests/test_steps.py`（`StdlibOnlyTests` が `handmade/` も見る。相対 import は数えず、試験が handmade を import するのは許す）、`src/Python/wiki-handmade/README.md`、`mise.toml`（`check` に `wiki:test src/Python/wiki-handmade`、説明文）、`spec/wiki/seed.json`（`mise run glossary:seed` で 70 → 77 語）、`CLAUDE.md`（2 章の表、3 章のタスク）、プランの 04 章。
- 変えていない: `spec/wiki/` の文書・試験・スキーマ（`seed.json` の作り直しだけ）、基準実装、既存の用語、用語のスキーマと検査、`.claude/`。
- 観察は `127.0.0.1` の自作サーバだけ（ポート 8004）。`transcripts/` に手元のパス・名前が無いことを `grep` で確かめた。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 契約テストが L1 まで通る | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run wiki:test src/Python/wiki-handmade` | ○ 終了コード 0、`wiki-handmade: reached L1 (target L1)`（L0 は 2 要求、L1 は 46 要求） |
| 試験が効いている | 作業用の写し（作業用の一時の場所）を 2 つ作って、それぞれ変えた。下の表 | ○ |
| `mise run handmade:test` | 同左 | ○ 79 件（4.1 の 30 件 + 4.2 の 49 件）、終了コード 0 |
| 標準ライブラリだけ | `StdlibOnlyTests`（`steps/`・`handmade/`・`tests/` の import を `sys.stdlib_module_names` と照合）。`dependencies = []` | ○ |
| 終了後に、使ったポートで待つプロセスが残らない | 試験の `test_stops_and_releases_the_port`、観察のあとの `ss -ltn`（8004）と `pgrep` | ○ 0 件 |
| `mise run check` | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run check` | ○ 終了コード 0（`md:lint` 0 件、`spec:check` で `seed.json` 77 語・関係 96 行・外部キー違反 0、`portal:check` の `astro check` 0 errors、`handmade:test` 79 件、基準実装の L2 と `handmade` の L1、`wiki:seedtest` 77 語、記録フックの試験 36 件） |

試験が効いているかの確認（作業用の写しで変えた）:

| 変更 | 契約テスト（L1） | 単体試験（`handmade:test`） |
| --- | --- | --- |
| `like_pattern` のエスケープを外す（`"%" + q + "%"`） | 落ちる。`l1_read.hurl` の 95・96 行目（`q=%25`、`total` が 0 のはずが 12）。`reached L0` | 2 件落ちる（`test_like_pattern`、`test_percent_underscore_backslash_are_literals`） |
| `esc` を何もしない関数にする | **落ちない**（`reached L1`。L1 の `seed.test.json` に `<` が無く、エスケープの検査は L2） | 4 件落ちる（`test_html_escapes_stored_values`、`…_in_list_and_related_links`、`…_query_echo`、`test_pagination_links_keep_q`） |

- ステージした差分の漏洩検査: 後述（コミットの前に実行）

## 残したこと

- **Anki のカード: 未着手**（仕組みがまだ無い）。`topics` に使える slug: `routing`、`middleware`、`content-negotiation`、`etag`、`conditional-request`、`cache-control`、`content-encoding`、4.1 の `http-1-1` など。
- **契約の曖昧だった所**（契約は変えていない）: (1) L1 の詳細が `#delete-form` の `[data-csrf]` を要求するが、L2 を作らない実装での値の扱いが書いていない（今は固定の文字列）。(2) L1 の `/terms/new`（`#new-link`）のリンク先は、L1 だけの実装では 404。契約テストはこの先を辿らない。(3) `Accept` による出し分けは契約が決めていない（URL で分けている）。
- **`shortcut:` で残した所**: 解説の「手を抜いた所」の表を見る。主なもの: 応答は `bytes` だけ（chunked の応答の道なし）、304 でも本文を作ってハッシュを取る、`Last-Modified`・`If-Match`・`Range` なし、gzip だけ、`/about` の 406 に型の一覧なし、削除フォームの CSRF は未照合、`/` で始まらない対象は 400。
- **4.3・4.4 に伝えること**: (1) `middleware.chain` に CORS を足せる。プリフライト（`OPTIONS`）は、ルータが今 `OPTIONS` を 405 にするので、CORS のミドルウェアを `router` の外側に置いて短絡させるか、`Router` に `OPTIONS` を足す。(2) Cookie の `Set-Cookie` は `Response.headers` が辞書なので 1 行しか持てない。複数の `Set-Cookie` を出すときは、`Response.headers` をリストにするか、`Set-Cookie` だけ別の入れ物にする必要がある。(3) TLS 化は `server.listen` の返すソケットを `ssl` で包めばよい（`run` はソケットだけを見る）。(4) `/` で始まらない対象（`CONNECT`、絶対形式）は `http.read_request` の `shortcut:` の所。(5) `python3 -m handmade` の `start` は `-I` を付けない。
- 確かめていないこと: Windows 側のブラウザでの表示、Nagle と遅延 ACK が原因だという説明（パケットの観察なし）、RFC 9110 の 5.3・12.5.5 の本文（解説の【未確認】）、同時接続が上限（16）を超えたときの挙動と長時間の負荷。
- Hurl の実行には、この機械では `LD_LIBRARY_PATH` の一時の回避が要る（`libxml2.so.2` が無い。回避の置き場は、スーパーバイザーが用意した一時の場所）。
