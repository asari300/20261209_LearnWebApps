---
chapter: 4
section: 2
name: ミニフレームワーク
state: wip
apps: [wiki-handmade]
terms: [routing, middleware, content-negotiation, etag, conditional-request, cache-control, content-encoding]
---

# 4.2 ミニフレームワーク（下書き）

状態: 下書き（S013、2026-12-10。S018 が 2026-12-17 に RFC の原文を読み直した。記録は `doc/research/web-proto-source-check-2026-12-17.md`）。カードは `content/cards/04-web-protocols/` にある（第 4 章で 60 枚）。

## この節で学ぶこと

- フレームワークが肩代わりしている仕事を、4.1 のソケットの上に自分で積んで確かめる。この節で積むのは 4 つ。**ルーティング**（URL を処理に結ぶ）、**ミドルウェア**（応答の前後に処理を重ねる）、**条件付きリクエスト**（`ETag` と `304`、`Cache-Control`）、**圧縮**（gzip）。
- 同じ URL の応答を、クライアントの希望（`Accept`、`Accept-Encoding`）で変える仕組み（コンテンツネゴシエーション）と、変えたことをキャッシュに知らせる `Vary`。
- 共通お題（用語集 Wiki）の契約 1.1.0 の **L1（読む）を全部**、契約テスト（Hurl）で通す。L2（書く）と、4.3 以降（CORS、Cookie、TLS、DNS、プロキシ、HTTP/2・3）は作らない。書き込みの入口（`#new-link`・`#edit-link`・削除フォーム）は L2 の要素なので、画面に出さない（契約 1.0.1 までは L1 の試験が要求していたので、動かない偽の要素を出していた。S014 で契約を直した）。

コードは [src/Python/wiki-handmade/handmade/](../../../src/Python/wiki-handmade/handmade/)。依存は標準ライブラリだけ。4.1 の `steps/04_keepalive.py` の読み書きの部品を `handmade/` に**写して**整えた（`steps/` は単独で動く教材なので、`handmade/` は `steps/` を import しない）。

## 用意するもの（確認日 2026-12-10、手元）

| 道具 | 版 | 使い方 |
| --- | --- | --- |
| Python | 3.14.7（`python3`）。試験は uv の 3.15.2 | `PORT=8004 python3 -m handmade`（このフォルダ `src/Python/wiki-handmade` で） |
| curl | 8.18.0 | `-si`（ヘッダーと本文）、`-D - -o /dev/null`（ヘッダーだけ）、`-H`（要求ヘッダー）、`--compressed`（gzip を求めて戻す） |
| Hurl | 8.1.0 | 契約テスト。`mise run wiki:test src/Python/wiki-handmade` |

起動は契約の 2（`PORT`・`HOST`・`WIKI_DB`・`WIKI_SEED`）に従う。`HOST` の既定は `127.0.0.1`（外へ出さない）。以下の出力は `transcripts/` に保存した実物（各ファイルの先頭に道具の版と日付。用語 77 語の `seed.json` で起動した）。

## 全体の形

```text
  ソケット ──▶ server.serve ──▶ http.read_request ──▶ Request
                  │                                       │
                  │                         ┌─────────────▼──────────────┐
                  │                         │ access_log                 │  ← 一番外側
                  │                         │  catch_errors              │
                  │                         │   conditional  (ETag, 304) │
                  │                         │    gzip_response           │
                  │                         │     db_session             │
                  │                         │      router ──▶ ハンドラ   │  ← 一番内側
                  │                         └─────────────┬──────────────┘
                  ◀────── server.send_response ◀──────── Response
```

| ファイル | 受け持つもの |
| --- | --- |
| [http.py](../../../src/Python/wiki-handmade/handmade/http.py) | `Request`・`Response`、`Reader`、要求の解析（4.1 の写し）、`negotiate`（`Accept`）、`accepts_coding`（`Accept-Encoding`） |
| [server.py](../../../src/Python/wiki-handmade/handmade/server.py) | 受け付け、接続ごとのスレッド、`serve`（読む → ハンドラ → 書く）、`send_response` |
| [router.py](../../../src/Python/wiki-handmade/handmade/router.py) | `Router`（パターン、引数、404・405） |
| [middleware.py](../../../src/Python/wiki-handmade/handmade/middleware.py) | `chain`、`access_log`、`catch_errors`、`conditional`、`gzip_response` |
| [app.py](../../../src/Python/wiki-handmade/handmade/app.py) | 用語集の L0・L1、DB、HTML と JSON、`/about`、鎖の組み立て（`create_app`）、起動（`main`） |

HTTP の文面（枠）を知っているのは `http.py` と `server.py` だけ。ほかは `Request` を受けて `Response` を返す関数でできている。

## 1. ルーティング（router.py）

ルータは「(メソッド, パスのパターン) → ハンドラ」の表。パターンは `/terms/{slug}` の形で、`{slug}` は `/` を含まない 1 区間に当たる（`Router.add` が正規表現に直す）。当たった区間は `req.params["slug"]` に入る。

- **先に登録した経路が先に当たる。** `/terms/new` を `/terms/{slug}` より先に置かないと、`new` という slug の用語を探してしまう。契約が `slug` に `new` を禁じている理由と同じ（L2 で `/terms/new` を作るため）。
- **パーセントエンコーディングは、区間ごとに戻す。** `/terms/a%2Fb` の `%2F` は区切りにならず、引数は `a/b`。先にパス全体を戻してから `/` で切ると、`%2F` が区切りに化ける。4.1 の `shortcut:`（「パーセントエンコーディングを戻さない」）を、ここで直した。
- **404 と 405 の違い。** パスが 1 つも当たらなければ 404、パスは当たるがメソッドが無ければ 405 で、`Allow` に使えるメソッドを入れる（RFC 9110 の 15.5.6 は `Allow` を求める。4.1 の確認）。`GET` の経路は `HEAD` も引き受ける（本文を省くのは `server.send_response`。RFC 9110 の 9.3.2 は、`HEAD` に `GET` と同じヘッダーを返すことを SHOULD とする）。
- ルータは `HttpError`（`status`、`headers` を持つ例外）を投げるだけで、応答の見た目は決めない。見た目は、アプリが `catch_errors` に渡す関数（`render_error`）が決める。`/api/` の下なら `problem+json`、それ以外は HTML の画面。

```bash
curl -si http://127.0.0.1:8004/api/terms/no-such-term      # 404 problem+json
curl -si -X DELETE http://127.0.0.1:8004/terms             # 405 と Allow: GET, HEAD
```

出力は `transcripts/07-router-negotiation.txt`。試験は `tests/test_handmade.py` の `RouterTests`（引数、先に当たる経路、`%2F`、404、405 の `Allow`、`HEAD`）。

## 2. ミドルウェア（middleware.py）

ミドルウェアは `(req, call_next) -> Response` の関数。`call_next(req)` で内側を呼ぶ。呼ぶ前が「行き」、呼んだあとが「帰り」。

```python
def chain(middlewares, endpoint):
    handler = endpoint
    for mw in reversed(middlewares):
        handler = _wrap(mw, handler)   # 内側から包んでいく
    return handler
```

`chain([a, b, c], endpoint)` は、行きが `a → b → c → endpoint`、帰りが逆。`a` が一番外側。内側を呼ばずに返してもよい（短絡）し、内側の応答を作り直してもよい。例外を応答にするのも、この形で書ける。

この節の鎖は、外側から次の順（`create_app` の `chain([...], router)`）。

| 順 | ミドルウェア | 受け持つもの | この位置の理由 |
| --- | --- | --- | --- |
| 1 | `access_log` | 1 行の記録（メソッド、対象、状態、本文のバイト数、ミリ秒） | `catch_errors` の外に置く。内側に置くと、例外が記録を飛ばして抜け、500 が記録に残らない（小演習 1） |
| 2 | `catch_errors` | `HttpError` と想定外の例外を応答にする | 想定外の例外の詳細は利用者に見せず、標準エラー出力の記録に残す |
| 3 | `conditional` | `ETag` を付け、`If-None-Match` が当たれば 304 に替える | `gzip_response` の外に置く（4 章で説明） |
| 4 | `gzip_response` | 受け付けるクライアントに、テキスト系の本文を gzip にする | 5 章 |
| 5 | `db_session` | 要求ごとに SQLite の接続を開き、応答のあとで閉じる（`req.state["conn"]`） | ルータの直前。DB が要るのはハンドラだけ |
| 6 | `router` | パターンを引いてハンドラを呼ぶ | 鎖の終点 |

`req.state` は、ミドルウェアからハンドラへ渡す入れ物（辞書）。接続のようなものを、グローバル変数でなく要求に結びつけて持つ。

試験: `MiddlewareTests`（行きと帰りの順、短絡、`catch_errors`、`access_log` の位置で 500 が記録に残るか）、`WikiTests.test_about_lists_the_chain_in_order`（`/about` が鎖の順を返す）。

## 3. コンテンツネゴシエーション（http.py の `negotiate`、app.py の `/about`）

同じ URI に複数の表現（言語、形式、圧縮）があるとき、クライアントが `Accept` などで希望を伝え、サーバーが選ぶ仕組み（[コンテンツネゴシエーション](../../glossary/content-negotiation.md)、RFC 9110 の 12、MDN）。

**契約は HTML と JSON を URL で分けている**（HTML は `/terms…`、JSON は `/api/terms…`）。契約テストはこの URL の応答を見るので、そこを `Accept` で出し分ける形には変えない。教材としての出し分けは、契約に無い `GET /about` に置いた。

- `negotiate(accept, offers)`: 出せる型の並び（`text/html`、`application/json`、`text/plain`。サーバーの好みの順）から、`Accept` に最も合う 1 つを選ぶ。
  - 範囲ごとの `q`（重み。RFC 9110 の 12.5.1）を、**最も細かく当たる範囲**（`text/html` が `text/*` より先、`*/*` が最後）で決める。`q=0` は「受け付けない」。
  - `q` が最大のものを選び、同点はサーバーの並びの先。`Accept` が無ければ先頭（クライアントはどれでもよい）。どれも受け付けなければ `None` で、`/about` は 406。
- 応答には **`Vary: Accept`** を付ける。URL が同じでも `Accept` で本文が変わることを、キャッシュに知らせるため（RFC 9111 の 4.1: キャッシュは `Vary` の挙げた要求ヘッダーの値も、保存した応答を使い回してよいかの鍵にする）。付けないと、`text/plain` を求めたクライアントの応答が、HTML を求めた次のクライアントに渡りうる。

```bash
curl -s -H 'Accept: application/json' http://127.0.0.1:8004/about
curl -s -H 'Accept: text/plain' http://127.0.0.1:8004/about
curl -s -D - -o /dev/null -H 'Accept: application/json;q=0.5, text/html' http://127.0.0.1:8004/about   # HTML（q が高い方）
curl -si -H 'Accept: image/png' http://127.0.0.1:8004/about                                           # 406
```

`/about` は、鎖の順と経路の表（`router.routes`）をそのまま見せる。教材のコードが自分の姿を返すので、読んだ順序と動きを突き合わせられる。

## 4. 条件付きリクエストとキャッシュ（conditional、Cache-Control）

**`ETag`** は、リソースのある版の識別子（[ETag](../../glossary/etag.md)）。サーバーが応答に付け、クライアントは次の要求で `If-None-Match` に入れて送り返す。サーバーは、今の版の `ETag` が当たれば、本文を付けずに **304 Not Modified** を返す（[条件付きリクエスト](../../glossary/conditional-request.md)、RFC 9110 の 13.1.2 と 15.4.5）。

`conditional` ミドルウェアのしたこと。

1. 内側から来た 200 の応答（`GET`・`HEAD`）に、本文の SHA-256 の先頭 20 桁を `"…"` で囲んで `ETag` に入れる（既にあれば尊重する）。
2. `If-None-Match` を読む。`"a", W/"b"` のような候補の並びと `*` に対応（`_etag_list`）。**弱い比較**で照合する（`W/` の有無を無視する。RFC 9110 の 13.1.2 は `If-None-Match` に弱い比較を MUST とする）。
3. 当たれば、本文の無い 304 を返す。304 は、200 なら付けたはずの `ETag`・`Cache-Control`・`Vary` を繰り返す（RFC 9110 の 15.4.5。`Date` は `server.py` が全応答に付ける）。`Content-Length` は付けない（RFC 9110 の 8.6: 304 には、200 の本文の長さと同じ値でなければ付けてはならない）。

```bash
curl -s -D - -o /dev/null http://127.0.0.1:8004/api/terms/http                                   # ETag: "2d3e8124c8100fa67c09"
curl -s -D - -o /dev/null -H 'If-None-Match: "2d3e8124c8100fa67c09"' http://127.0.0.1:8004/api/terms/http   # 304
```

出力は `transcripts/08-conditional.txt`。`W/`、`*`、複数の候補はどれも 304、当たらなければ 200。無い用語に `*` を付けても 404（無いものに「変わっていない」とは言えない）。304 のあとも同じ接続で次の要求に答えられる（`curl -v` に `Reusing existing`）。

**`Cache-Control`**（[Cache-Control](../../glossary/cache-control.md)、RFC 9111 の 5.2）は、アプリが応答ごとに決める。

| 応答 | 値 | 意味 |
| --- | --- | --- |
| HTML と JSON（DB から作る） | `no-cache` | 保存してよいが、使う前に必ずサーバーに確かめる（`ETag` が活きる）。「保存しない」ではない |
| `/assets/wiki.css` | `public, max-age=3600` | 1 時間は確かめずに使ってよい |
| `/healthz` | `no-store` | どのキャッシュにも保存させない |

ここで見せたいのは、`Cache-Control: no-cache` と `ETag` と 304 が**組になって**働くこと。毎回サーバーに聞くが、変わっていなければ本文は流れない。

**`conditional` を `gzip_response` の外に置く理由。** `ETag` は、**実際に送るバイト列**のハッシュ。gzip にした応答と、しない応答は別の表現で、強い検証子は表現ごとに別でなければならない（RFC 9110 の 8.8.3.3）。外側に置けば、圧縮のあとの本文を見るので、別の値になる（`transcripts/09-gzip.txt`: 6558 バイトの応答と、gzip の 2750 バイトの応答で `ETag` が違う）。内側に置くと、同じ `ETag` で違うバイト列を返す。gzip は `mtime=0` で作るので、同じ本文からは毎回同じバイト列ができ、`ETag` が安定する。

**手を抜いた所（`shortcut:`）。** 304 の場合も、内側で本文を作り、圧縮し、ハッシュまで取る（CPU を使う）。本文を作るのが重くなったら、更新の印（版、更新時刻）から `ETag` を作る。`Last-Modified` と `If-Modified-Since` は作らない。

## 5. 圧縮（gzip_response）

本文を gzip にして、`Content-Encoding: gzip` を付ける（[Content-Encoding](../../glossary/content-encoding.md)、RFC 9110 の 8.4）。

- 条件（`gzip_response`）: 状態が 200、`Content-Encoding` がまだ無い、型が `text/*`・`application/json`・`application/problem+json`・`image/svg+xml`、本文が 256 バイト以上、`Accept-Encoding` に `gzip`（`q` が 0 より大きい。`*` も可。`accepts_coding`）。
- **`Accept-Encoding` が無いときは、圧縮しない。** RFC 9110 の 12.5.3 は、ヘッダーが無ければ「どの符号化でも受け付ける」とみなすが、サーバーが圧縮する義務は無い。無圧縮が安全。
- **`Vary: Accept-Encoding` は、クライアントが gzip を求めなくても付ける**（圧縮の対象になりうる応答には）。共有のキャッシュが、gzip の版を、gzip を話せないクライアントへ渡さないため。小さい本文（`/healthz`）は、圧縮の対象にならないので `Vary` も付かない。内側が付けた `Vary: Accept` は残して、つなぐ（`Vary: Accept, Accept-Encoding`）。
- 小さい本文を圧縮しない理由は、ヘッダーと CPU の分で得にならないから。下限の 256 は教材用の値で、RFC に由来しない。

```bash
curl -s -o /dev/null -w '%{size_download}\n' http://127.0.0.1:8004/api/terms                                # 6558
curl -s -o /dev/null -w '%{size_download}\n' -H 'Accept-Encoding: gzip' http://127.0.0.1:8004/api/terms    # 2750
curl -s --compressed http://127.0.0.1:8004/api/terms | head -c 44
```

出力は `transcripts/09-gzip.txt`。gzip の `ETag` で条件付きリクエストをすると 304（`Vary` は繰り返し、`Content-Encoding` は付かない）。gzip の `ETag` を、gzip でないクライアントの要求に付けると、当たらず 200。

## 6. 4.1 の上限と、直した `shortcut:`

4.1 の上限とタイムアウトは、そのまま引き継いだ（リクエスト行 8192 バイト、要求の頭 16384 バイト、本文 1 MiB、要求を読み切るまで合計 10 秒、持続的接続の待ち 5 秒、スレッド 16 本）。4.1 が「4.2 で直す」と残した 5 つのうち、パーセントエンコーディング（1 章）と、次の 3 つを直した。

| 4.1 の `shortcut:` | 4.2 の対応 |
| --- | --- |
| 同じ値の `Content-Length` の重複を 400 にする | `5, 5` や 2 行の同じ値は 1 つにまとめる。値が違えば 400（RFC 9110 の 8.6 は、同じ値の重複は拒んでも 1 つにまとめてもよい（MAY）） |
| 1 接続あたりの要求数に上限が無い | 100 を超えたら `Connection: close` で閉じる（`MAX_REQUESTS_PER_CONNECTION`） |
| `Expect: 100-continue` に応えない | 本文を待つクライアントに、先に `100 Continue` を返す。知らない期待は 417（RFC 9110 の 10.1.1） |

直さなかったもの: `chunked` 以外の転送符号化（`gzip, chunked` など）は 501 のまま。要求の本文の圧縮は扱わない（圧縮したのは**応答**）。`/` で始まらない対象は、4.4（プロキシ）で足す。

## 7. 守る線

| 線 | コードの場所 |
| --- | --- |
| SQL の値は必ずプレースホルダ（`?`）で渡し、文字列に埋め込まない | `app.search`・`app.get_term`。`WHERE` の列名は固定の並びから作り、利用者の入力は入れない |
| `LIKE` の `%`・`_`・`\` は文字として扱う | `app.like_pattern`（`\`、`%`、`_` の順にエスケープ）と SQL の `ESCAPE '\'`。契約の 5 と `l1_read.hurl` の `q=%25` などが見る |
| HTML に出す値は必ずエスケープする | `app.esc`（`html.escape(quote=True)`）。一覧・詳細・関係のリンク・検索窓の値・ページ送りの URL まで通す。URL の部分は `quote` してから通す |
| 待つのは既定で `127.0.0.1` | `app.main`（`HOST` の既定）。試験が子プロセスの `listening on` の行で確かめる |
| 要求の上限とタイムアウト | 6 章 |

**試験が効いているかの確認**（作業用の写しで、一部を外して落ちるかを見た。結果は小演習 2 と作業記録）:

- `like_pattern` のエスケープを外す: 契約テストの `l1_read.hurl` の `q=%25`（95・96 行目）が落ち（`total` が 0 のはずが 12）、`reached L0` で止まる。単体試験は `test_like_pattern` と `test_percent_underscore_backslash_are_literals` が落ちる。
- `esc` を何もしない関数にする: **L1 の契約テストは落ちない**（L1 の `seed.test.json` に `<` を含む値が無く、エスケープの検査は L2 の `definition` で行うため）。単体試験は 4 件が落ちる（`test_html_escapes_stored_values`、`…_in_list_and_related_links`、`…_query_echo`、`test_pagination_links_keep_q`）。契約が見ない所の守りは、自分の試験で持つ必要がある。

## 8. 契約テスト（L1 を全部）

`app.toml` は `level = "L1"`。`mise run wiki:test src/Python/wiki-handmade` が `reached L1 (target L1)`（L0 は 2 要求、L1 は 46 要求）。プランは「L1 の一覧と詳細まで、検索は小演習」としていたが、契約テストは L1 のファイルに検索を含むので、検索も実装して L1 を全部通した。`GET /api/terms?q=` と `GET /terms?q=` は同じ `app.search` を使う。

実測の観察を 1 つ。最初の版は、応答の頭と本文を `sendall` で 2 回に分けて送っていて、L1 の 46 要求が **1787 ミリ秒**かかった（1 要求 40 ミリ秒弱）。頭と本文を 1 回の `sendall` にまとめたら **39 ミリ秒**になった。小さい書き込みが続くと、Nagle のアルゴリズム（送信側は、未確認のデータがあるあいだ小さいセグメントをためる）と、受信側の遅延 ACK（確認をすぐ返さず少し待つ）が重なって、待ちが出る、という説明に合う（RFC 9293 の 3.7.4 は Nagle を「未送達確認のデータがあるあいだ、満杯のセグメントになるまでためる」ものとして SHOULD で実装し、アプリが個々の接続で切れる手段を MUST とする。3.8.6.3 は遅延 ACK を SHOULD で実装し、遅れは 0.5 秒未満（MUST）とする。3.7.4 は、Nagle と遅延 ACK の組み合わせに問題が出うることも述べる。2026-12-17 に原文で確認）。【未確認: パケットの観察（`tcpdump` など）はしていない。原因の説明は、結果から推した仮説】

## 手を抜いた所（`shortcut:`）

| 場所 | 足りないこと | 直すとき |
| --- | --- | --- |
| `Response` | 本文は `bytes` だけ。4.1 の chunked の応答を出す道は持たない | 大きな応答や逐次の出力が要る章 |
| `conditional` | 304 でも本文を作って圧縮してからハッシュを取る。`Last-Modified`・`If-Modified-Since`・`If-Match`（412）・`Range` は作らない | 重くなったとき。L2 の更新で `If-Match` |
| `gzip_response` | gzip だけ（`br`・`deflate` は扱わない）。小さい本文の下限 256 は教材用 | 必要になったとき |
| `/about` | 406 の本文に出せる型の一覧を入れない（RFC 9110 の 15.5.7 は SHOULD） | エラーの画面に一覧を渡す道を作るとき |
| `http.read_request` | `chunked` だけ（ほかは 501）、chunk-ext とトレーラは捨てる、`/` で始まらない対象は 400 | 4.4（プロキシ） |

## 小演習

1. **記録の位置。** `app.create_app` の鎖で `access_log` と `catch_errors` を入れ替え、例外を投げるハンドラへ要求する。記録に何が出るか。なぜか。
   - 答え: 500 の応答は返るが、記録の行が出ない。`access_log` が内側にあると、ハンドラの例外が `access_log` の「帰り」を通らずに抜け、`catch_errors` が受けるときには、記録の処理が終わっている。記録が外側なら、`catch_errors` が作った 500 を `access_log` が見られる（`MiddlewareTests.test_access_log_order_decides_whether_500_is_logged` が、両方の形で確かめている）。
2. **`LIKE` のエスケープを外す。** 作業用の写しで `like_pattern` を `"%" + q + "%"` にして、契約テストと単体試験を回す。どこで落ちるか。`esc` を外すと、契約テストは落ちるか。
   - 答え: 7 章。`q=%25` は SQL の `LIKE '%%%'` になり、すべての語に当たる。契約テストは `l1_read.hurl` の 95 行目で落ちる。`esc` を外しても L1 の契約テストは通る（エスケープの契約テストは L2）。その穴は、単体試験が埋める。
3. **条件付きリクエストを予測する。** `GET /api/terms/http` の `ETag` を `E` とする。次の `If-None-Match` で、状態は何か。(a) `E`、(b) `W/E`、(c) `*`、(d) `"x", E`、(e) `"x"`、(f) 無い用語に対する `*`。そのあと `transcripts/08-conditional.txt` と照らし、(a) の応答のヘッダーが 200 のときと何が違うかを挙げる。
   - 答え: (a)〜(d) は 304、(e) は 200、(f) は 404。(a) の 304 は、`Content-Type` と `Content-Length` が無く、`ETag`・`Cache-Control`・`Vary` は繰り返される。

プランの小演習 2（「`ETag` を作るミドルウェアを足して `If-None-Match` で 304 を返す」）は、このコードがすでに答えを持つので、上の 3 に置き換えた。プランの小演習 4（検索）は、検索まで実装して L1 を通したので、小演習 2 に替えた。

## 試験

```bash
mise run handmade:test                        # 79 件（4.1 の 30 件と、4.2 の 49 件）
mise run wiki:test src/Python/wiki-handmade   # reached L1 (target L1)
```

標準の `unittest` だけ。`tests/test_handmade.py` は、`Request` を直接アプリに渡す試験（ルータ、鎖、`negotiate`、`ETag` と 304、gzip、エスケープ、`LIKE`、ページ送り、`/about`）、ソケットペアの試験（`Content-Length` の重複、`Expect`、要求数の上限、304 と `HEAD` に本文が無いこと）、子プロセスで `python3 -m handmade` を起動する試験（既定で `127.0.0.1`、1 本の接続で 3 要求、304 のあとの続き、終了後にポートが閉じること）の 3 層。標準ライブラリだけであることの検査（`StdlibOnlyTests`）は、`steps/`・`handmade/`・`tests/` を見る。

## 出典

確認日は 2026-12-10（URL を開いて確かめた範囲）。RFC は、取得した範囲（RFC 9110 は先頭から 500000 字目まで。RFC 9111 は先頭 100000 字）で確かめた。2026-12-17 に RFC 9110・9111・9293 の全文を取得して、引用の節を読み直した（本文の印のある所）。

- RFC 9110 HTTP Semantics（STD 97、2022-06）。8.4（`Content-Encoding`、gzip は 8.4.1.3）、8.6（`Content-Length`: 同じ値の重複は拒否か 1 つにまとめる、304 での扱い）、8.8.3 と 8.8.3.3（`ETag`、符号化ごとに強い検証子が別）、9.3.2（`HEAD`）、10.1.1（`Expect`、417）、12.5.1（`Accept` の `q`）、12.5.3（`Accept-Encoding` が無いとき）、13.1.2（`If-None-Match` の弱い比較）、15.4.5（304 に付けるヘッダー）、15.5.7（406）: <https://www.rfc-editor.org/rfc/rfc9110.html>
- RFC 9111 HTTP Caching（STD 98、2022-06）。4.1（`Vary` とキャッシュの鍵）、4.3（検証）、5.2 と 5.2.2.1・5.2.2.4・5.2.2.5・5.2.2.9（`Cache-Control` の `max-age`・`no-cache`・`no-store`・`public`）: <https://www.rfc-editor.org/rfc/rfc9111.html>
- コンテンツネゴシエーション、ETag、HTTP 条件付きリクエスト、Cache-Control、Content-Encoding（MDN）: <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Content_negotiation>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/ETag>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Conditional_requests>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Cache-Control>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Content-Encoding>
- Routing、Using middleware（Express。他のフレームワークでの用語の使われ方の参照）: <https://expressjs.com/en/guide/routing.html>、<https://expressjs.com/en/guide/using-middleware.html>

【未確認】

- 2026-12-17 に原文で確かめた: RFC 9110 の 5.3 は、同じ名前の複数のヘッダー行を、受け手がカンマ（と空白）でつなげて 1 行にしてよい（MAY）とし、`Set-Cookie` を例外（つなげられない）とする。12.5.5 は、`Vary` を、選択に使った要求ヘッダーの名前の一覧とし、キャッシュは、一覧の要求ヘッダーの値が同じでなければ、保存した応答を（再検証なしに）使ってはならない（MUST NOT。9111 の 4.1 と同じ内容）と言う。15.5.18 の 417 は、`Expect` の期待が満たせなかったときで、本文はその 1 文だけ。10.1.1 は、100-continue 以外の期待には 417 を返してよい（MAY）と言う。
- Nagle のアルゴリズムと遅延 ACK が原因だという説明（8 章）。パケットの観察はしていない。
- Windows 側のブラウザーで `/about` や gzip の応答がどう見えるか。ブラウザーは使っていない。
- 同時接続が上限（16）を超えたときの挙動と、長時間の負荷。
