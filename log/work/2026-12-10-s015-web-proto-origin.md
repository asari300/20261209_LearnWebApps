# S015 `web-proto-origin`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s015-web-proto-origin` |
| worktree | `.git-worktree/s015-web-proto-origin` |
| 章と節 | 第 4 章 4.3 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

自作のミニフレームワーク `handmade/` に、CORS のミドルウェアと Cookie の発行を足し、オリジンとサイトの違い、Cookie の属性、単純要求とプリフライトを観察できるようにする。試験、`curl` での観察、解説 `4-3-origin-cookie-cors.md`、用語 5〜8 語。4.4 以降、Anki のカードは範囲外。**ブラウザでの観察はエージェントが行わず**、ユーザーの手順を解説に書く。

## 決めたこと

- **CORS の設定の受け方**: `cors(origins=(), methods, headers, max_age, credentials)` を関数の引数で受け、アプリは環境変数 `HANDMADE_CORS_ORIGINS`（カンマ区切り）と `HANDMADE_CORS_CREDENTIALS=1` から作る（`create_app(…, cors_origins, cors_credentials)`）。既定は空 = 何も許さない。契約の環境変数（`PORT`・`HOST`・`WIKI_DB`・`WIKI_SEED`）とは別の名前にして、契約を変えていない。誤った設定（`*` と資格情報、末尾が `/` のオリジンなど）は起動のときに `ValueError`。理由: 設定の誤りは、実行中に黙って許すより、起動で止める方が安全。
- **プリフライトの置き場**: ルータに足さず、ミドルウェアで短絡させる。CORS は全経路に同じ規則をかける横断の関心で、ルータは経路ごとの表だから。ルータは `OPTIONS` を 405 のまま。
- **`cors` の位置**: `access_log` の内側、`catch_errors` の**外側**。内側だと 404・405 に CORS のヘッダが付かず、ブラウザには「CORS の失敗」としか見えない。試験とトランスクリプトで確かめた。
- **応答の入れ物の直し方**: `Response.headers`（辞書）は変えず、`Response.cookies`（文字列のリスト）を足し、`server.send_response` が 1 つずつ 1 行で書く。理由: 辞書の形を変えると、`conditional`・`gzip_response`・全ハンドラに手が入る。`Set-Cookie` だけが、同じ名前の行をカンマでつなげられない（RFC 9110 の 5.3）ので、そこだけ別の入れ物にした。
- **許さないオリジン**: 要求は処理し、CORS のヘッダを付けない（`Vary: Origin` だけ付ける）。プリフライトは 403。`*` は資格情報なしのときだけ許し、そのとき `Vary` は付けない。
- **Cookie の検査は 2 重**: `make_cookie`（値・名前・`Path`・`Domain`・`Max-Age`・`SameSite`・接頭辞の条件を検査。`SameSite=None` に `Secure` が無ければ拒む）と、`send_response`（どの行にも CR・LF・NUL があれば `ValueError`）。観察用の経路は、利用者の値を `quote(value, safe="")` で符号化してから入れる。
- **観察用の経路**（契約に無い）: `/lab/cookie`（属性を選んで発行、届いた Cookie を表示。条件違反は発行せず理由を出す。`also=1` で 2 本目）、`/lab/echo`（`GET`・`POST`・`PUT`・`DELETE`。CORS の相手）、`/lab/page`（別ポートで開く観察ページ。`api` は `127.0.0.1` か `localhost` の http だけ）。別ポートの形は、**同じサーバを 2 つ起こす**（静的ページを別に作らない）。
- **不具合を試験が見つけた**: `REASONS` に 204・403 が無く、プリフライトの 204 で `send_response` が `KeyError` になり接続が切れた。単体試験（`Request` を直接渡す）では出ず、子プロセスの試験で見つかった。204・403 を足した。
- **用語を 7 語足した**: `origin`、`same-site`、`cors-preflight`、`samesite-attribute`、`httponly-attribute`、`secure-attribute`、`cookie-prefix`。URL は WebFetch で開いて確かめた（MDN ja 4 件、RFC 6265 の 4.1.2.5・4.1.2.6、6265bis の datatracker、HTML Standard）。`samesite-attribute` の別名 `SameSite` は、`same-site` の英語名と正規化後に重なって落ちたので外した。
- **6265bis の状態**: Internet-Draft（-22、2025-12-01）。datatracker は「RFC Ed Queue」、RFC Editor は「Blocked、Final Approval Pending」、RFC 番号は無い（2026-12-10 に確認）。
- **プランを直した**（同じコミット）: `doc/plan/chapters/04-web-protocols.md` の 3・8・10 と置き場所の案（`cookie.py`）。

## やったこと

- 足した: `src/Python/wiki-handmade/handmade/cookie.py`、`tests/test_origin.py`、`content/chapters/04-web-protocols/4-3-origin-cookie-cors.md`、`transcripts/10-cors-simple-preflight.txt`・`11-cookie.txt`、`content/glossary/` の 7 語、この作業記録。
- 変えた: `handmade/http.py`（`Response.cookies`、`REASONS` に 204・403）、`handmade/server.py`（`Set-Cookie` を 1 つずつ書く、CR・LF・NUL を拒む）、`handmade/middleware.py`（`cors`、`add_vary`。`gzip_response` が `add_vary` を使う）、`handmade/app.py`（`/lab/…`、設定、鎖に `cors`）、`tests/test_handmade.py`（`/about` の鎖の期待に `cors`）、`README.md`、`spec/wiki/seed.json`（`mise run glossary:seed` で 77 → 84 語）、`mise.toml`（`handmade:test` の説明文）、`CLAUDE.md`（2 章・3 章）、プランの 04 章。
- 変えていない: `spec/wiki/` の文書・試験・スキーマ（`seed.json` の作り直しだけ）、基準実装、既存の用語、用語のスキーマと検査、`.claude/`。
- 観察は `127.0.0.1` の自作サーバだけ（ポート 8004〜8007、`localhost` は curl の cookie jar の比較で 8004 へ 1 回）。終了後、PID を指して止め、`ss -ltn` で 0 件を確かめた。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `mise run handmade:test` が通る。標準ライブラリだけ | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run handmade:test`。`StdlibOnlyTests` が `tests/` も見る | ○ 111 件（4.1 の 30 件、4.2 の 50 件、4.3 の 31 件）、終了コード 0 |
| 契約の応答を壊していない | `mise run wiki:test src/Python/wiki-handmade` | ○ `wiki-handmade: reached L1 (target L1)`、終了コード 0 |
| `curl` での観察 | `transcripts/10-cors-simple-preflight.txt`、`11-cookie.txt`（許可されたオリジン、許可されないオリジン、プリフライトの許可と拒否 3 通り、資格情報つき、起動の誤り 2 通り、`Set-Cookie` の属性・複数・入力の CR・LF、cookie jar） | ○ 先頭に道具の版と日付。手元のパス・名前は `grep` で 0 件 |
| 終了後に待つプロセスが残らない | `kill` を PID で指定、`ss -ltn \| grep -E ':800[4-9]'` | ○ 0 件 |
| `mise run check` | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run check` | ○ 終了コード 0（`md:lint` 0 件、`wiki:seedtest` 84 語、`handmade:test` 111 件、`handmade` の L1、記録フックの試験 36 件、`portal:check` 通過） |

- ステージした差分の漏洩検査: 0 件（`whoami`・git の名前とメールアドレス・ホームのパス・トークンの形で `git diff --cached` を検索）

## 残したこと

- **ブラウザでの観察: 未着手（ユーザーが行う）**。解説 7 章に、起動の手順、開く URL、見る場所、予測の表がある。結果の欄は【未確認: ブラウザでの観察はユーザーが行う】のまま。
- **Anki のカード: 未着手**（仕組みがまだ無い）。`topics` に使える slug: `origin`、`same-site`、`cors`、`cors-preflight`、`cookie`、`samesite-attribute`、`httponly-attribute`、`secure-attribute`、`cookie-prefix`、`same-origin-policy`。
- **`shortcut:` で残した所**: 解説の「手を抜いた所」の表を見る。主なもの: `Access-Control-Expose-Headers` を出さない、オリジンは完全一致だけ、`Expires`・`Partitioned` を作らない、CR・LF の応答は 500 でなく接続を閉じる、`/lab/cookie` は `GET` で発行、`Domain` を受けない。
- **確かめていないこと**: ブラウザでの全部（Console の文面、Cookie の送信、`http://127.0.0.1` での `Secure` の扱い）、Windows のブラウザから WSL の `127.0.0.1` に届くか、プリフライトの応答にも `Access-Control-Allow-Credentials` が要るか（Fetch のアルゴリズムの本文は読んでいない）、6265bis の本文の詳細、`Access-Control-Max-Age` の各ブラウザの上限。
- **4.4 に伝えること**: (1) `server.listen` の返すソケットを `ssl` で包めば TLS 化できる（`run` はソケットだけを見る）。TLS 化すると `Secure` の Cookie と `https://` のオリジンが観察できる（`SameSite` の「スキームも含めて比べる」判定、`__Host-` の実物）。(2) `Response.cookies` と `send_response` の CR・LF の検査は共通の部品。(3) `/` で始まらない対象（`CONNECT`、絶対形式）は `http.read_request` の `shortcut:` の所。(4) `cors` は `scheme://host[:port]` だけを受ける。TLS のポートのオリジン（`https://127.0.0.1:8444`）もそのまま書ける。
- **契約の曖昧だった所**: なし（契約は変えていない。L1 の応答は、`cors` の設定が空なら 1 バイトも変わらない）。
- Hurl の実行には、この機械では `LD_LIBRARY_PATH` の一時の回避が要る（`libxml2.so.2` が無い）。
