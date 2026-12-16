# wiki-handmade（生のソケットから作る HTTP/1.1 と、ミニフレームワーク）

第 4 章の学習用の実装。フレームワークも `http.server` も使わず、標準ライブラリの `socket` だけで、(1) HTTP/1.1 のサーバを 4 段階で作り（4.1）、(2) その上に、ルータとミドルウェアを持つ小さなフレームワーク `handmade/` を作って、共通お題（用語集 Wiki）の **L1 まで**を契約テストで通す（4.2）。(3) 4.3 で CORS と Cookie を足した。(4) 4.4 で、環境変数で TLS 化でき（`HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY`）、`lab/` に DNS とプロキシの道具を置いた。解説は [4.1 ソケットから HTTP/1.1](../../../content/chapters/04-web-protocols/4-1-socket-http1.md)、[4.2 ミニフレームワーク](../../../content/chapters/04-web-protocols/4-2-mini-framework.md)、[4.3 オリジン・Cookie・CORS](../../../content/chapters/04-web-protocols/4-3-origin-cookie-cors.md)、[4.4 TLS・DNS・プロキシ](../../../content/chapters/04-web-protocols/4-4-tls-dns-proxy.md)。外へ出さない学習用で、既定では `127.0.0.1` だけで待つ。

| ファイル | 中身 |
| --- | --- |
| `steps/01_echo.py`〜`04_keepalive.py` | 4.1。TCP のエコー → 固定の応答 → 要求の解析 → 持続接続と chunked。各ファイルは単独で動く |
| `handmade/http.py` | 要求と応答の型、要求の解析（`steps/04` の部品を写して整えたもの）、`Accept` の交渉 |
| `handmade/server.py` | ソケット、接続ごとのスレッド（上限 16）、1 本の接続あたりの要求数の上限（100）、応答の書き出し、TLS の設定 `make_tls_context`（4.4。TLS 1.2 以上、ALPN `http/1.1`、`SSLKEYLOGFILE`） |
| `handmade/router.py` | `/terms/{slug}` の形のパターン、経路の引数、404・405（`Allow`） |
| `handmade/middleware.py` | 鎖（`chain`）、`access_log`、`cors`（4.3。単純要求とプリフライト）、`catch_errors`、`conditional`（`ETag` と 304）、`gzip_response` |
| `handmade/cookie.py` | 4.3。`make_cookie`（`Set-Cookie` の 1 行を、属性と接頭辞の条件を検査して作る）、`parse_cookie_header` |
| `handmade/app.py` | 用語集の L0・L1（HTML と JSON）、`/about`（`Accept` で出し分ける、契約に無い URL）、観察用の `/lab/cookie`・`/lab/echo`・`/lab/page`（4.3。契約に無い URL）、起動 |
| `lab/` | 4.4。`dns_query.py`（DNS を UDP で組み立てて読む）、`dns_fake.py`（`127.0.0.1` の応答役）、`proxy.py`（フォワードプロキシ。許可リストの外は 403）。手順は `lab/README.md` |
| `app.toml`・`schema.sql`・`wiki.css` | 契約の 13 のメタ情報（`level = "L1"`）。`schema.sql` と `wiki.css` は `spec/wiki/` の正の写し（`mise run spec:check` が一致を見る） |
| `tests/` | `test_steps.py`（4.1）、`test_handmade.py`（4.2）、`test_origin.py`（4.3）、`test_tls_dns_proxy.py`（4.4）。標準の `unittest` |
| `pyproject.toml` | `dependencies = []`。Python の版と lock のためだけに置く（パッケージではない） |

`handmade/` は `steps/` を import しない（`steps/` は単独で動く教材なので、部品を写して使っている）。

## 動かす

```bash
cd src/Python/wiki-handmade
python3 -I steps/04_keepalive.py 8004                  # 4.1 の最後の段
PORT=8004 WIKI_DB=/tmp/wiki.db WIKI_SEED=../../../spec/wiki/seed.json python3 -m handmade   # 4.2 の用語集。HOST の既定は 127.0.0.1
curl -si http://127.0.0.1:8004/api/terms/http
curl -s -H 'Accept: text/plain' http://127.0.0.1:8004/about
```

CORS と Cookie の観察（4.3）。CORS の設定は契約に無い環境変数で渡す（既定は空 = 何も許さない）。

```bash
PORT=8004 WIKI_DB=/tmp/wiki-a.db WIKI_SEED=../../../spec/wiki/seed.json HANDMADE_CORS_ORIGINS=http://127.0.0.1:8005 python3 -m handmade   # API（別オリジン 8005 に読み取りを許す。資格情報も許すなら HANDMADE_CORS_CREDENTIALS=1）
PORT=8005 WIKI_DB=/tmp/wiki-b.db WIKI_SEED=../../../spec/wiki/seed.json python3 -m handmade                                             # ページを出す側
curl -s -D - -o /dev/null -H 'Origin: http://127.0.0.1:8005' http://127.0.0.1:8004/lab/echo
# ブラウザで http://127.0.0.1:8005/lab/page?api=http://127.0.0.1:8004 と http://127.0.0.1:8004/lab/cookie（手順は 4.3 の解説の 7 章）
```

TLS（4.4）。証明書は自己署名で、`log/local/certs/` に作る（**コミットしない**。作り方は `lab/README.md`）。2 つの変数は**契約に無い**。両方あるときだけ TLS で、片方だけなら起動しない。無ければ平文（契約テストはこちら）。

```bash
C=../../../log/local/certs
PORT=8444 WIKI_DB=/tmp/wiki-tls.db WIKI_SEED=../../../spec/wiki/seed.json HANDMADE_TLS_CERT=$C/cert.pem HANDMADE_TLS_KEY=$C/key.pem python3 -m handmade   # 鍵ログは SSLKEYLOGFILE=<パス> を足す（値は秘密。log/local/ に置く。サーバは、ファイルを先に 0600 で作る）
curl -v --cacert $C/cert.pem https://localhost:8444/healthz
```

`python3 -m handmade` に `-I` を付けないのは、`-I`（隔離モード）が cwd を import の探索に入れず、`handmade` が見つからないため。

## 試験

```bash
mise run handmade:test                          # uv run --locked python -I -W error::ResourceWarning -m unittest discover -s tests
mise run wiki:test src/Python/wiki-handmade     # 契約テスト（Hurl）。reached L1 (target L1)
```

## English summary

A learning implementation for chapter 4, using only the Python standard library (`dependencies = []`). Section 4.1 builds an HTTP/1.1 server from a raw TCP socket in four self-contained steps (`steps/`). Section 4.2 adds `handmade/`, a mini framework on top of the same socket code: a path-pattern router (404/405 with `Allow`), a middleware chain (access log, CORS, error-to-response, `ETag` with `304`, gzip), and the glossary wiki levels L0 and L1 of the shared contract (`app.toml` says `level = "L1"`; `mise run wiki:test src/Python/wiki-handmade` reports `reached L1`). `/about` is an extra, non-contract URL that demonstrates `Accept` content negotiation. Section 4.3 adds a CORS middleware (simple requests and preflight; empty allow-list by default, configured with `HANDMADE_CORS_ORIGINS`), multiple `Set-Cookie` lines, a validated cookie builder (attributes, `__Host-` rules, no CR/LF injection) and non-contract lab pages under `/lab/`. Start it with `PORT=8004 python3 -m handmade` (it listens on `127.0.0.1` unless `HOST` says otherwise). Section 4.4 adds optional TLS (`HANDMADE_TLS_CERT` and `HANDMADE_TLS_KEY` set together; TLS 1.2+, ALPN `http/1.1`; plain HTTP otherwise) and `lab/` with a hand-made DNS client over UDP, a local DNS responder and an allow-listed forward proxy (see `lab/README.md`). Tests are plain `unittest` (`mise run handmade:test`).
