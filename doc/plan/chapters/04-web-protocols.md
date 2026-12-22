# 第 4 章 Web の仕組みとプロトコル — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約テスト・`seed.json`・lint の規約）、第 2 章（用語のスキーマ）、第 3 章（カードの検証）
- 見積もり: 節 5 個、セッション 6 回

## 1. ねらい

- HTTP のメッセージ（開始行・ヘッダ・本文・`Content-Length` と chunked）を、生のバイト列として読み書きできる。
- フレームワークが肩代わりしている仕事（受け付け、解析、ルーティング、ミドルウェア、直列化、キャッシュの検証、圧縮）を、自作した版と比べて言える。
- オリジン・Cookie の属性・CORS のプリフライトが、どの要求でどう効くかをブラウザで確かめられる。
- TLS 1.3 のハンドシェイク、ALPN、DNS の問い合わせ（A・AAAA・HTTPS レコード）を道具で観察できる。
- HTTP/1.1・HTTP/2・HTTP/3 の違い（多重化、ヘッダ圧縮、QUIC とトランスポート）を、手元で観察した出力を根拠に説明できる。

## 2. 範囲

やること: HTTP の意味論（RFC 9110）、HTTP/1.1、HTTP/2、HTTP/3 と QUIC、TLS 1.3、DNS、URL とオリジン、Cookie、CORS、キャッシュ（`Cache-Control`、`ETag`、条件付き要求）、圧縮、コンテンツネゴシエーション、フォワードプロキシと `CONNECT`。Python の標準ライブラリだけでミニフレームワークを自作する。

やらないこと（持ち主）:

- WebSocket・SSE・WebTransport（第 16 章）。この章では `Upgrade` と `101` があることを示すだけにする。
- API の形式（REST・GraphQL・gRPC、OpenAPI）（第 6 章）。
- 証明書の運用（ACME、Let's Encrypt、更新）、リバースプロキシ（nginx・Caddy）（第 18 章）。この章の証明書は手元の自己署名だけ。
- 攻撃の事例（CSRF、Cookie の盗用、CORS の誤設定）（第 13 章）。この章は仕組みまで。
- 本番向けの性能。自作サーバは学習用で、外部に公開しない。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（確認日 2026-12-09） |
| --- | --- | --- | --- |
| 4.1 ソケットから HTTP/1.1 | `steps/01_echo.py`〜`04_keepalive.py`（エコー → 固定応答 → 要求の解析 → keep-alive と chunked） | TCP の受け付け、要求行とヘッダの解析、`Content-Length`、chunked、持続接続 | Python 3.14.7（手元）、`socket`・`selectors`、curl 8.18.0（手元）、RFC 9112 |
| 4.2 ミニフレームワーク | `handmade/`（ルータ、ミドルウェアの鎖、HTML と JSON の応答）。用語集の L0 と L1 の全部（検索を含む。S013） | ルーティング、ミドルウェア、コンテンツネゴシエーション（`Accept`）、`ETag` と `304`、`Cache-Control`、gzip | `sqlite3`・`gzip`・`hashlib`・`json`（標準）、RFC 9110・9111 |
| 4.3 オリジン・Cookie・CORS | CORS のミドルウェア `cors`、Cookie の発行 `cookie.py` と属性の切り替え `/lab/cookie`、別ポートの観察用ページ `/lab/page`（S015。同じサーバを別のポートで 2 つ起こす。ブラウザでの観察はユーザー） | URL の構成、オリジンとサイトの違い、`SameSite`・`Secure`・`HttpOnly`・`__Host-`、単純要求とプリフライト | WHATWG Fetch（3.3 CORS protocol）、RFC 6265 と 6265bis-22 |
| 4.4 TLS・DNS・プロキシ | `handmade` の TLS 化（環境変数 `HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY`。S017）、DNS の問い合わせを UDP で組む `lab/dns_query.py`（と、手元の応答役 `lab/dns_fake.py`）、`CONNECT` を通すフォワードプロキシ `lab/proxy.py`（中継先は許可リスト） | TLS 1.3 のハンドシェイク、ALPN、SNI、鍵ログ、DNS のレコード型と再帰、`absolute-form` と `CONNECT` | `ssl`（OpenSSL 3.6.4 に結合）、`openssl` CLI 4.1.0、dig 9.20.24（すべて手元）、RFC 9846・9460 |
| 4.5 HTTP/2 と HTTP/3 の観察 | `src/Python/proto-lab-h2h3/`（Hypercorn で同じ応答を h1・h2・h3 で出す。S024 で作成） | 接続の前置き、フレーム、ストリームの多重化、HPACK と QPACK、QUIC、`Alt-Svc` | Hypercorn 0.18.0、aioquic 1.10.0、curl 8.24.0（`--http2`・`--http3-only`・`--alt-svc`）、RFC 9113・9114・9000・9204・7541・7838（S024、2026-12-23） |

置き場所（案）:

```text
src/Python/wiki-handmade/      # 共通お題の自作版。依存は標準ライブラリだけ
  pyproject.toml               # dependencies = []。dev に pytest と ruff（S012: 4.1 は unittest だけで、dev も空。pytest と ruff は第 0 章の設定が決まってから足す）
  handmade/{server,http,router,middleware,cookie,app}.py   # cookie.py は S015（4.3）
  steps/01_echo.py, 02_fixed_response.py, 03_parse.py, 04_keepalive.py   # S012 で作成済み
  lab/{dns_query,dns_fake,proxy}.py, lab/README.md（観察の手順。S017 で作成済み）
  tests/
src/Python/proto-lab-h2h3/     # 第三者のライブラリを使う観察用。wiki-handmade と分ける
content/chapters/04-web-protocols/
content/cards/04-web-protocols/
```

起動は `PORT=8004 python3 -m handmade`（TLS は環境変数 `HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY` を足して、ポート 8444。契約の起動の約束は `PORT` などの環境変数で、`app.toml` の `start` も `python3 -m handmade` のため、コマンドの引数ではなく環境変数にした。S017）。観察の出力は `content/chapters/04-web-protocols/transcripts/` に、日付と道具の版を添えて保存する。

## 4. 共通お題との関係

- 全レベルには乗らない。`wiki-handmade` で **L0（`/healthz`、トップページ、名前 `handmade` の表示）と L1（一覧・詳細・検索。HTML と JSON）の全部**まで作る（S013）。契約テストはレベルごとのファイルで、L1 に検索が入っているので、検索も実装する。
- データは契約の起動の約束（`WIKI_DB`・`WIKI_SEED`）に従う。SQLite のファイルを使い、メモリ DB は採らない（S013）。スキーマは `spec/wiki/schema.sql` の写し。
- HTML と JSON は、契約が URL で分けている（`/terms…` と `/api/terms…`）。`Accept` で出し分ける教材は、契約に無い `GET /about` に置いた（S013。契約テストが見る応答は変えない）。
- 契約テストは `mise run wiki:test src/Python/wiki-handmade`（`app.toml` の `level = "L1"` まで Hurl を当てる。ポートは実行器が選ぶ）。L2（書く）は扱わない。

## 5. ポータルへの載せ方

- タイトル: ソケットから作る Web — HTTP/1.1 から HTTP/3 まで
- 概要（50 字）: 標準ライブラリだけで HTTP サーバとミニフレームワークを書き、h1・h2・h3 を道具で観察する。
- サムネイル: `curl -v` の出力（`> GET` と `< HTTP/1.1 200`）と、自作サーバのトップページを左右に並べた画面。
- タグ: `protocol`、`http`、`tls`、`dns`、`python`
- 島の案 1: 「HTTP メッセージ分解器」。生の要求を貼ると、開始行・ヘッダ・本文に色分けし、各ヘッダの用語ページへリンクする（ブラウザだけで動く）。
- 島の案 2: h1・h2・h3 の同じ要求を、`transcripts/` の保存出力から並べて切り替える比較表。

## 6. 用語の候補

| slug | 日本語名 | slug | 日本語名 |
| --- | --- | --- | --- |
| `http` | HTTP | `http-semantics` | HTTP の意味論 |
| `http-1-1` | HTTP/1.1 | `http-2` | HTTP/2 |
| `http-3` | HTTP/3 | `quic` | QUIC |
| `tcp` | TCP | `tls-1-3` | TLS 1.3 |
| `alpn` | ALPN | `sni` | SNI |
| `dns` | DNS | `dns-https-record` | HTTPS レコード（SVCB） |
| `url` | URL | `origin` | オリジン |
| `same-site` | 同一サイト | `http-cookie` | Cookie |
| `samesite-attribute` | SameSite 属性 | `cors` | CORS |
| `cors-preflight` | プリフライト要求 | `http-cache` | HTTP キャッシュ |
| `cache-control` | Cache-Control | `etag` | ETag |
| `conditional-request` | 条件付き要求 | `content-negotiation` | コンテンツネゴシエーション |
| `content-encoding` | Content-Encoding（圧縮） | `chunked-transfer-coding` | chunked 転送 |
| `persistent-connection` | 持続接続 | `head-of-line-blocking` | HoL ブロッキング |
| `hpack` | HPACK | `qpack` | QPACK |
| `alt-svc` | Alt-Svc | `forward-proxy` | フォワードプロキシ |
| `http-connect` | CONNECT メソッド | `middleware` | ミドルウェア |
| `routing` | ルーティング | `status-code` | ステータスコード |

関係の例:

- `http-3` 前提 `quic`。`quic` 関連 `tls-1-3`。
- `http-2`・`http-3` 上位 `http-semantics`（意味論は版によらず共通）。
- `hpack` 代替 `qpack`（HTTP/3 で置き換え）。
- `cors-preflight` 上位 `cors`。`cors` 前提 `origin`。
- `etag` 関連 `conditional-request`。`tls-1-3` 仕様 RFC 9846。

## 7. Anki のカードの例

目標は 60 枚（穴埋め 40、穴埋め選択 20）。`answer` は 1 始まりの番号（exam の書式に合わせる）。

```yaml
- id: Z-PROTO-001
  topics: [http-1-1]
  text: HTTP/1.1 で本文の長さを先に示せないとき、本文を区切って送る転送の方式を[[chunked]]という。
- id: Z-PROTO-002
  topics: [etag]
  text: 条件付き GET でキャッシュが有効なとき、サーバは本文を付けずにステータスコード[[304]]を返す。
- id: Z-PROTO-003
  topics: [tls-1-3]
  text: TLS のハンドシェイクで、使うアプリケーションプロトコル（h2 など）を合意する拡張を[[ALPN]]という。
- id: S-PROTO-001
  topics: [http-3]
  question: HTTP/3 が下に使うトランスポートは[[]]である。
  choices: [TCP, QUIC, SCTP, DTLS]
  answer: 2
- id: S-PROTO-002
  topics: [cors-preflight]
  question: CORS のプリフライト要求に使う HTTP のメソッドは[[]]である。
  choices: [HEAD, GET, OPTIONS, CONNECT]
  answer: 3
```

## 8. 小演習の案

1. `Content-Length` を付け忘れた応答を `steps/03`（閉じるので動く）と `steps/04`（持続接続なので客が待ち続ける）で返し、`curl -v` で違いを観察して直す（解答: 長さの計算と `Connection: close` の使い分け。S012 で 4.1 の演習 1 にした）。5 は 4.1 の演習 2（505）、4.1 の演習 3 は「`Content-Length` と `Transfer-Encoding` が両方ある要求」を足したもの。
2. 【S013 で替えた】`ETag` と `304` のミドルウェアは 4.2 の本体にした。代わりに、`If-None-Match` の 6 通りの値で状態を予測し、`curl` で確かめる（4.2 の小演習 3）。
3. CORS のミドルウェアで許可するオリジンを 1 つに絞り、別ポートのページから `fetch` したときの成功と失敗をブラウザの Console で確かめる（S015: 4.3 の小演習 2。ブラウザの手順は解説の 7 章。エージェントは `curl` までで、結果は【未確認】のまま）。
4. 【S013 で替えた】検索は 4.2 の本体で実装し、L1 を全件通した。代わりに、`LIKE` のエスケープを外して契約テストの落ち方を見る（4.2 の小演習 2）。
5. `curl --http2-prior-knowledge` を自作の h1 サーバに当て、届いた前置き `PRI * HTTP/2.0` を記録して `505` か切断で応じる。

## 9. 前提と環境

- 外への通信の範囲（2026-12-16 にユーザーが決めた。7.8）: 4.4・4.5 で外へ出してよいのは、公開のリゾルバへの DNS の問い合わせだけ（予約済みの名前、全部で 10 回以内）。TLS・プロキシ・`curl` は `127.0.0.1` に限る。下の「公開ホストへの `dig`・`curl -I`・`openssl s_client`」はこの範囲に絞る（S017 は DNS を 6 回）。
- 手元で確認済み（2026-12-09）: Python 3.14.7（uv には 3.15.2 もある）、curl 8.18.0（Features に `HTTP2` あり、**`HTTP3` は無い**。`--http3` の指定だけは存在する）、`openssl` 4.1.0（`s_client` に `-quic`・`-alpn`・`-keylogfile`・`-trace` がある）、dig 9.20.24、`ss`。
- 無いもの: `nghttp`・`h2load`・`tcpdump`・`tshark`。
- HTTP/2 の観察: Hypercorn（h2 は既定で入る）を TLS で立て、`curl -v --http2 --cacert <証明書> https://localhost:8443/` で `ALPN: server accepted h2` と `* using HTTP/2` を見る。h2c は `--http2-prior-knowledge`。
- HTTP/3 の観察: 【S024、2026-12-23】手元の curl 8.24.0（Homebrew）は `HTTP3` を持ち、`--http3-only` で `127.0.0.1` の Hypercorn につながった。下は立案時の記述。手元の curl では不可。確かめ方は `curl -V | grep -w HTTP3`（無ければ非対応）。代わりに (a) `uv add 'hypercorn[h3]'` で h3 を出し、aioquic の例のクライアントで受ける、(b) `openssl s_client -quic -alpn h3 -connect <公開ホスト>:443` で QUIC のハンドシェイクだけを見る、(c) ブラウザの開発者ツールの Network の Protocol 列で `h3` を見る（公開サイト）。
- パケットの観察: エージェントは `curl --trace-ascii`、自作サーバの `--dump`（受けたバイト列の 16 進表示）、`SSLKEYLOGFILE` の出力までを用意する。
- RAM 7 GB: 同時に動かすのは自作サーバ 1 個と Hypercorn 1 個まで。スレッドは要求ごとに 1 本、上限 16。

エージェントができること:

- uv での Python の依存の追加（`proto-lab-h2h3` だけ）、自己署名の証明書の生成（`openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1`。出力先は `log/local/certs/`）。
- `127.0.0.1` での起動と観察、公開のリゾルバへの DNS の問い合わせ（上の範囲だけ。公開ホストへの `curl -I`・`openssl s_client` は行わない）。

ユーザーが行うこと:

- `tcpdump` の導入（sudo）や Windows 側の Wireshark での取得と、鍵ログでの復号。
- HTTP/3 に対応した curl の導入（ディストリの版か自前のビルド）。
- ブラウザ（Windows 側）での CORS・Cookie・`h3` の観察とスクリーンショット。

## 10. セッション分割

| 順 | `<topic>` 候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `web-proto-socket` | 4.1。`steps/`、解説、カード 12 枚 | 第 0 章の後ならいつでも |
| 2 | `web-proto-minifw` | 4.2。`handmade/`、契約テストの L1 全部（S013 で通過） | 1 の後。契約テストの確定（第 0 章）が要る |
| 3 | `web-proto-origin` | 4.3。CORS・Cookie のミドルウェアと観察ページ（S015 で作成。ブラウザでの観察はユーザーが行う） | 2 の後。4 と並行可 |
| 4 | `web-proto-tls-dns` | 4.4。TLS 化、`dns_query.py`、`proxy.py`（S017 で作成。DNS の問い合わせは外へ 6 回、それ以外は 127.0.0.1。ブラウザでの観察はユーザーが行う） | 2 の後。3 と並行可 |
| 5 | `web-proto-h2h3` | 4.5。`proto-lab-h2h3/`、比較の記録 | 1 の後。2〜4 と並行可（S024 で作成。ブラウザでの観察はユーザーが行う） |
| 6 | `web-proto-review` | 用語の参照、カードの解き直し、解説の通し読み、島 | 最後 |

## 11. 完了の定義

- `wiki-handmade` が標準ライブラリだけ: `uv run python -c "import ast,sys,pathlib; m={n.split('.')[0] for p in pathlib.Path('handmade').rglob('*.py') for x in ast.walk(ast.parse(p.read_text())) if isinstance(x,(ast.Import,ast.ImportFrom)) for n in ([a.name for a in x.names] if isinstance(x,ast.Import) else [x.module or ''])}; bad=m-set(sys.stdlib_module_names)-{'handmade',''}; assert not bad, bad"` が成功する。
- `pyproject.toml` の `dependencies` が空。
- `uv run pytest` が通る（要求の解析、chunked、ルータ、`ETag` と `304`、gzip、CORS のプリフライト、`dns_query` の組み立てと解読を単体で試す）。
- 契約テストの L0 と L1 の全件が通る（`mise run wiki:test src/Python/wiki-handmade` が `reached L1 (target L1)`。S013 で確認）。
- `ruff check` と `ruff format --check` が通る（設定は第 0 章）。
- `transcripts/` に h1・h2 の `curl -v` 出力と、`openssl s_client` と `dig` の出力があり、各ファイルの先頭に道具の版と日付がある。h3 は取れた方法を記録し、取れなければ理由を書く。
- ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カードの検証の ERROR が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: 契約テストに、レベル（`l0`・`l1`…）と機能（`search` など）のマーカーと、接続先 URL の引数を付けてほしい。HTML と JSON の出し分けの規則（拡張子か `Accept` か）を決めてほしい。実装ごとのポート番号の割り当て（案: この章は 8004）。
- 第 2 章へ: §6 の slug を予約。`tls-1-3` と第 18 章の証明書の語（`x509-certificate` など）の境界を決めてほしい。
- 第 6 章へ: コンテンツネゴシエーションは仕組みだけをこの章で扱い、API の版の出し分けは第 6 章に渡す。
- 第 13 章へ: Cookie の属性と CORS の解説ページへリンクしてもらい、攻撃の演習はこの章の `handmade` を壊した版で作ってもよい。
- 第 16 章へ: `Upgrade` と `101` の説明はこの章の 4.1 に一段落だけ置くので、そこから先を受け持ってほしい。
- 第 18 章へ: 自己署名の証明書の先（ACME、リバースプロキシ）を受け持ってほしい。
- 第 26 章へ: `handmade` を比較表の「フレームワークなし」の基準線に入れる案。

## 13. リスクと未決事項

- HTTP/3 は手元の curl 8.24.0 で観察できた（S024）。ブラウザでの観察は、エージェントだけでは確かめられない。
- WSL2 のネットワーク（NAT かミラー）によって、Windows のブラウザから `127.0.0.1:8004` に届くかが変わる。
- Cookie の改訂（6265bis）は RFC になる直前で、番号が付くと出典と用語の書き換えが要る。
- 自作サーバに安全上の穴があっても、`127.0.0.1` だけで待ち受けて外に出さない。

ユーザーに聞くこと:

1. パケットの観察を、`tcpdump` の導入（sudo）と Windows 側の Wireshark のどちらで行うか。どちらも行わず `--trace-ascii` と自作サーバの記録で済ませてもよいか。
2. HTTP/3 に対応した curl をユーザーが入れるか、aioquic とブラウザでの観察で済ませるか。
3. エージェントが公開ホスト（`example.com` など）に `dig`・`curl -I`・`openssl s_client` を当ててよいか。

## 14. 出典

確認日はすべて 2026-12-09。

- RFC 9110 HTTP Semantics（Internet Standard、STD 97、2022-06）: <https://www.rfc-editor.org/info/rfc9110>
- RFC 9111 HTTP Caching（STD 98、2022-06、RFC 7234 を廃止）: <https://www.rfc-editor.org/rfc/rfc9111.html>
- RFC 9112 HTTP/1.1（STD 99、2022-06）: <https://www.rfc-editor.org/rfc/rfc9112.html>
- RFC 9113 HTTP/2（Standards Track、2022-06、RFC 7540・8740 を廃止）: <https://www.rfc-editor.org/rfc/rfc9113.html>
- RFC 9114 HTTP/3（Standards Track、2022-06、QUIC は RFC 9000 を参照）: <https://www.rfc-editor.org/rfc/rfc9114.html>
- RFC 9000 QUIC: <https://www.rfc-editor.org/rfc/rfc9000.html>（本文は未取得。刊行日と更新の有無は【未確認】）
- RFC 9846 TLS 1.3（Proposed Standard、2026-07、RFC 8446 を廃止。draft-ietf-tls-rfc8446bis から）: <https://datatracker.ietf.org/doc/draft-ietf-tls-rfc8446bis/>
- draft-ietf-httpbis-rfc6265bis-22（2025-12-01。RFC Ed Queue、RFC 番号は未付与）: <https://datatracker.ietf.org/doc/draft-ietf-httpbis-rfc6265bis/>
- RFC 9460 SVCB と HTTPS レコード（Proposed Standard、2023-11）: <https://www.rfc-editor.org/info/rfc9460>
- WHATWG Fetch（Last Updated 2026-12-08、3.3 CORS protocol）: <https://fetch.spec.whatwg.org/>
- curl の HTTP/3（安定は ngtcp2 だけ、quiche は実験的）: <https://curl.se/docs/http3.html>
- curl の機能名 `HTTP3`（`CURL_VERSION_HTTP3`）: <https://curl.se/libcurl/c/curl_version_info.html>
- curl の man ページ（8.24.0 を記述）: <https://curl.se/docs/manpage.html>
- Hypercorn 0.18.0（2025-11-08、h3 は extra `h3`）: <https://pypi.org/project/hypercorn/>
- aioquic 1.9.3（Python 3.10 以上。リリース日は【未確認】）: <https://pypi.org/project/aioquic/>

【未確認】: aioquic の例のクライアント（`http3_client.py`）が wheel に含まれるか（リポジトリから取得が要る見込み）。ブラウザに手元の h3 を強制する方法。HTTP/3 対応の curl を mise で入れられるか。
