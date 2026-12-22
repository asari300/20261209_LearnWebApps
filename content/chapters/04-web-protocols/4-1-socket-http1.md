---
chapter: 4
section: 1
name: ソケットから HTTP/1.1
state: wip
apps: [wiki-handmade]
terms: [socket, http-1-1, persistent-connection, chunked-transfer-coding, content-length, request-line, request-smuggling]
---

# 4.1 ソケットから HTTP/1.1（下書き）

状態: 下書き（S012、2026-12-10。S018 が 2026-12-17 に RFC の原文を読み直した。記録は `doc/research/web-proto-source-check-2026-12-17.md`）。カードは `content/cards/04-web-protocols/` にある（第 4 章で 60 枚）。

## この節で学ぶこと

- HTTP/1.1 は「CRLF で区切ったテキストを TCP のバイトの流れに載せたもの」であること。ソケットから、受け付け・解析・応答を自分で書く。
- メッセージの切れ目（`Content-Length`、chunked、接続を閉じる）を、どう決めるか。決め方が食い違うと何が起きるか（HTTP request smuggling）。
- 持続的接続（keep-alive）で、1 本の接続に複数の要求が流れる様子。
- 自作の「手を抜いた所」を、`shortcut:` のコメントで残す習慣。

コードは [src/Python/wiki-handmade/steps/](../../../src/Python/wiki-handmade/steps/)。依存は標準ライブラリだけで、4 つのファイルはどれも単独で動く。段が進むほど前の段に足している（`diff 03_parse.py 04_keepalive.py` で差が読める）。

## 用意するもの（確認日 2026-12-10、手元）

| 道具 | 版 | 使い方 |
| --- | --- | --- |
| Python | 3.14.7（`python3`）。試験は uv の 3.15.2 | `python3 -I steps/<ファイル> [ポート]` |
| curl | 8.18.0（`curl -V`） | `-v`（送受信の行を見る）、`-N`（出力を溜めない）、`-0`（HTTP/1.0）、`--http0.9` |
| nc | OpenBSD netcat（Debian patchlevel 1.234-1） | 生のバイト列を送る。`printf` と組む（下の注意） |

- ポートは引数か環境変数 `PORT`。`0` なら OS が空きを選び、起動時に `listening on 127.0.0.1:<ポート>` と出す。待つのは `127.0.0.1` だけ（外へ出さない）。
- **`nc` で手打ちすると、改行が LF だけになる。** HTTP の行末は CRLF なので、`printf 'GET / HTTP/1.1\r\nHost: x\r\n\r\n' | nc -q 1 127.0.0.1 <ポート>` の形で送る。
- 以下の出力は `transcripts/` に保存した実物（各ファイルの先頭に道具の版と日付）。Date ヘッダーと curl の手元のポートは、取るたびに変わる。

## 段 1: エコー（01_echo.py）

`socket()` → `bind()` → `listen()` → `accept()` の 4 手で TCP の受け付けを作り、`recv()` したバイト列を `sendall()` で返すだけ。HTTP はまだ無い。

```bash
python3 -I steps/01_echo.py 8001
printf 'hello\nworld\n' | nc -q 1 127.0.0.1 8001     # hello と world が返る
```

見どころ:

- `recv()` は「相手の 1 回の `send` と同じ区切りで返る」とは限らない。TCP はバイトの流れで、区切りを持たない（[ソケット](../../glossary/socket.md)、[TCP](../../glossary/tcp.md)）。この事実が、段 2 以降の「どこまでが 1 つの要求か」の問題になる。
- `recv()` が空のバイト列を返したら、相手が閉じた合図。
- 1 接続ずつ処理するので、つないだまま黙るクライアントがいると、ほかのクライアントが待たされる（`shortcut:`。段 4 で直す）。

観察: `curl --http0.9 -m 2 http://127.0.0.1:8001/hello` は、自分が送った要求がそのまま返ってくる（`transcripts/01-echo.txt`）。curl は返ってきた文字列を応答の本文として扱い、接続が閉じるのを待つので、`-m 2` で打ち切るまで終わらない。

## 段 2: 固定の応答（02_fixed_response.py）

何を聞かれても、同じ HTTP/1.1 の応答を返す。要求は「空行（CRLF CRLF）まで」読んで捨てる。段 1 との差は 2 つ。

1. 要求の終わりを見つけるまで、`recv()` を繰り返して読み足す（`while b"\r\n\r\n" not in buf`）。
2. 返すのは、ステータス行、ヘッダー行、空行、本文を CRLF でつないだバイト列 `RESPONSE`。`Content-Length` は本文のバイト数（文字数ではない）。

```bash
python3 -I steps/02_fixed_response.py 8002
curl -v http://127.0.0.1:8002/
```

```text
> GET / HTTP/1.1
> Host: 127.0.0.1:8002
> User-Agent: curl/8.18.0
> Accept: */*
>
< HTTP/1.1 200 OK
< Content-Type: text/plain; charset=utf-8
< Content-Length: 19
< Connection: close
<
hello from step 02
```

`>` が curl の送った行、`<` が受けた行。`Connection: close` を付けて 1 回答えたら閉じるので、本文の終わりは `Content-Length` と接続の終わりの両方で分かる。パスも `?x=1` も見ていないので、`/anything/else` も同じ応答になる（`shortcut:` で残してある）。

## 段 3: 要求の解析（03_parse.py）

要求を解析して、メソッドとパスで応答を変える。不正な要求には 4xx・5xx を返す。この段が教材の中心で、`read_request()` が「リクエスト行 → ヘッダー → 本文」の順に取り出す。

### リクエスト行とヘッダー

形は `method SP request-target SP HTTP-version CRLF`、続いて `名前: 値 CRLF` を並べ、空行で終わる（[リクエスト行](../../glossary/request-line.md)、[HTTP ヘッダー](../../glossary/http-header.md)）。コードが断る形と、返す応答は次のとおり。

| 入力 | 応答 | 根拠 |
| --- | --- | --- |
| リクエスト行が 3 つの部分でない、メソッドが不正な文字、バージョンの書式が違う、非 ASCII | 400 | RFC 9112 の 2.2（文法に合わない並びには 400 を返して接続を閉じることを SHOULD）と 3 章（リクエスト行の形） |
| リクエスト行が 8192 バイトを超える | 414 | RFC 9112 の 3 章（8000 オクテット以上を扱うことを推奨。長すぎる対象には 414 を MUST）、RFC 9110 の 15.5.15 |
| 要求の頭（リクエスト行とヘッダー）が 16384 バイトを超える | 431 | RFC 6585 の 5 章 |
| `HTTP/2.0` など 1.0・1.1 以外 | 505 | RFC 9110 の 15.6.6 |
| 名前と `:` の間に空白がある、`:` が無い、行頭が空白（obs-fold） | 400 | RFC 9112 の 5.1（名前と `:` の間の空白は MUST で 400）、5.2（obs-fold は、受け手が 400 で拒むか SP に置き換えるかのどちらか（MUST）。コードは 400） |
| LF だけ・CR だけの行末 | 400 | 行末の解釈が相手によって割れるのを避ける（下の「密輸」） |
| HTTP/1.1 で Host が 0 個か 2 個以上 | 400 | RFC 9112 の 3.2 |
| `/` で始まらない対象（`*`、絶対形式、`CONNECT` の形） | 400 | 手を抜いた所（4.4 で足す） |

数字の上限（8192、16384、1 MiB）は、手元で決めた教材用の値。RFC が決めているのは、「少なくとも 8000 オクテットは扱うこと」まで。

### 本文の長さ

要求に本文があるか、どこまでかは、`Content-Length` と `Transfer-Encoding` で決まる（RFC 9112 の 6.3、[Content-Length](../../glossary/content-length.md)）。コードは次のとおり。

| 入力 | 応答 | 根拠 |
| --- | --- | --- |
| `Content-Length` と `Transfer-Encoding` が両方ある | 400（接続も閉じる） | RFC 9112 の 6.1: 拒んでよい（MAY）。通すなら閉じることが MUST。6.3 の 3 は `Transfer-Encoding` が優先と言う |
| `Content-Length` が `+5`・`-1`・`0x5`・空・2 行に分かれた別の値 | 400（接続も閉じる） | RFC 9112 の 6.3 の 5: 枠が壊れているので復旧不能として扱い、400 のあと閉じる（MUST） |
| 本文が 1 MiB を超える | 413 | RFC 9110 の 15.5.14 |
| `Content-Length` も `Transfer-Encoding` も無い | 本文は 0 バイト | RFC 9112 の 6.3 の 7 |
| `Transfer-Encoding`（段 3 だけ） | 501 | RFC 9112 の 6.1（知らない転送符号化には 501 を SHOULD）。段 4 で対応する |

`int("+5")` や `int("0x5", 16)` は Python が受け付けてしまうので、先に `re.fullmatch(r"[0-9]+", …)` で形を確かめる。「言語の関数が受け付ける」と「プロトコルが許す」は別。

### 時間

要求を読み切るまでの合計を 10 秒に区切る（`Reader.deadline`）。`recv()` 1 回ごとの制限だと、1 バイトずつ送るクライアントが、サーバーを占め続けられる。最初のバイトが来たあとで止まった要求には 408 を返す（頭だけ届いて本文が 1 バイトも来ない要求も。`Reader.started` の旗で見分ける。S020 で直した。それまでは「バッファに残りがあるか」で見ていて、頭を読み終えたあとのバッファは空なので、この場合は 408 を返さず黙って閉じていた）。何も送らない接続（持続的接続で次の要求が来ない間も）は黙って閉じる。

### 試す

```bash
python3 -I steps/03_parse.py 8003
curl -v 'http://127.0.0.1:8003/info?a=1'         # 解析の結果（メソッド・対象・版・ヘッダー）が本文に出る
curl -v -d 'abc' http://127.0.0.1:8003/echo       # 本文は Content-Length の 3 バイトだけ読む
curl -s -i -X DELETE http://127.0.0.1:8003/       # 405 と Allow（RFC 9110 の 15.5.6 は Allow を MUST とする）
printf 'GET / HTTP/1.1\r\nHost : x\r\n\r\n' | nc -q 1 127.0.0.1 8003   # 400 malformed header line
```

出力は `transcripts/03-parse.txt`。`/info` のヘッダー名が小文字なのは、名前を小文字にして保存しているため（ヘッダー名は大文字小文字を区別しない）。

## 段 4: 持続的接続と chunked（04_keepalive.py）

段 3 に足したのは次の 4 つ。

1. **持続的接続。** `serve()` が、閉じるまで次の要求を読み続ける。HTTP/1.1 は既定で接続を使い回す（RFC 9112 の 9.3、[持続的接続](../../glossary/persistent-connection.md)）。閉じるのは、要求に `Connection: close` があるとき、要求が HTTP/1.0 のとき、エラーのとき。次の要求を待つ間は、5 秒（`IDLE_TIMEOUT`）で黙って閉じる。
2. **要求の chunked。** `read_chunked()` が、「16 進のサイズ CRLF データ CRLF …… 0 CRLF [トレーラ] CRLF」を読む（RFC 9112 の 7.1、[チャンク転送符号化](../../glossary/chunked-transfer-coding.md)）。`int(x, 16)` は `+5` や `5_0` も受けるので、ここでも先に 16 進の形を確かめる。
3. **応答の chunked。** `GET /chunked` は、長さを先に言わず、かたまり 3 つを 0.3 秒おきに送る（`encode_chunk()`）。`Content-Length` は付けない。HTTP/1.0 のクライアントは chunked を知らないので、全部つないで長さを付ける。
4. **スレッド。** 接続ごとに 1 本、同時に 16 本まで（`BoundedSemaphore`）。使い切ったら、新しい接続は OS の待ち行列に積まれる。

```bash
python3 -I steps/04_keepalive.py 8004
curl -v http://127.0.0.1:8004/ http://127.0.0.1:8004/info     # 2 つ目の前に "Reusing existing http: connection"
curl -v -N http://127.0.0.1:8004/chunked                        # < Transfer-Encoding: chunked。piece 1〜3 が 0.3 秒おき
printf 'GET /chunked HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' | nc -q 1 127.0.0.1 8004 | od -c   # 生のバイト列
```

`od -c` で見ると、本文は次のとおり（`transcripts/04-keepalive.txt`）。`8` は 16 進のサイズ（`piece 1\n` の 8 バイト）。

```text
8 CRLF piece 1 LF CRLF 8 CRLF piece 2 LF CRLF 8 CRLF piece 3 LF CRLF 0 CRLF CRLF
```

### HTTP request smuggling（要求の密輸）

`Content-Length` と `Transfer-Encoding` の両方を持つ要求は、受け手が「どちらで切るか」で、境目の位置が変わる。手前の装置（プロキシなど）が `Content-Length`、奥のサーバーが `Transfer-Encoding` で切ると、本文の末尾に付けた別の要求が、手前の検査を通らずに奥へ届く（RFC 9112 の 11.2、[HTTP request smuggling](../../glossary/request-smuggling.md)。攻撃の事例は第 13 章が受け持つ）。教材のコードは両方ある要求を 400 で拒み、接続を閉じる（閉じないと、残りのバイトが次の要求として読まれる）。`transcripts/04-keepalive.txt` の「密輸の形」の要求は 400 だけが返り、後ろの `GET /smuggled` は処理されない。

### HTTP/2 の前置き、Upgrade、101

`curl --http2-prior-knowledge` は、HTTP/2 の接続の前置き `PRI * HTTP/2.0` から始める。段 4 は版を見て 505 を返す（`nc` で前置きだけを送ると見える。curl 側は応答を h2 として読めず、`curl: (16)` で諦める）。HTTP/2 の中身は 4.5 で扱う。

別のプロトコルへの切り替えを求める `Upgrade` ヘッダーと、受け入れるときの `101 Switching Protocols` もある。`Upgrade` は「HTTP/1.1 から、同じ接続のまま別のプロトコルへ移る」ための仕組み（RFC 9110 の 7.8）。WebSocket はこの仕組みで始まる。段 4 は `Upgrade` を無視する。WebSocket の実装は第 16 章が受け持つ。

## 手を抜いた所（`shortcut:`）

コードの中に `shortcut: <足りないこと>、<いつ直すか>` の形で残している。主なもの。

| 段 | 足りないこと | 直すとき |
| --- | --- | --- |
| 1・2・3 | 1 接続ずつ処理する（遅いクライアントが全体を止める） | 段 4（スレッド） |
| 2 | 上限が無い、`Date` が無い、要求の中身を見ない | 段 3 |
| 3・4 | 対象は `/` で始まる形だけ。パーセントエンコーディングを戻さない | 4.4（プロキシ）、4.2（ルータ） |
| 3・4 | 同じ値の `Content-Length` の重複も 400 にする | 4.2 |
| 4 | 1 接続あたりの要求の数に上限が無い | 4.2 |
| 4 | `chunked` だけ（`gzip, chunked` などは 501）。chunk-ext とトレーラは捨てる | 4.2（圧縮） |
| 4 | `Expect: 100-continue` に応えない（curl は 1 MiB を超える本文で付け、1 秒待って送る） | 4.2 |
| 3・4 | 先頭の余分な空行を許さない（RFC 9112 の 2.2 は、サーバーはリクエスト行の前の空行を少なくとも 1 つは無視することを SHOULD とする。段 3・4 のコードはこの SHOULD を満たさない。2026-12-17 に原文で確認）。4.2 の `handmade/http.py` は、S020 で 1 つだけ読み捨てるようにした（2 つ以上は 400） | 段 3・4 は必要になったとき |
| 4 | `Reader.buf` が bytes で、読むたびに残りをコピーする。1 バイトずつの chunked（1 MiB で 100 万個）は、2 乗に伸びる（S020 の実測: 1 MiB を 1 バイトのチャンクで送ると 23.9 秒。10 秒の制限に当たる）。`handmade/http.py` は `bytearray` に直した（同じ入力で 3.2 秒） | 4.2 で直した（`handmade/`） |

## 小演習

1. **`Content-Length` を付け忘れる。** `03_parse.py` の `build_response` から `Content-Length` の行を消して、`curl -v http://127.0.0.1:8003/` を実行する（段 3 は 1 要求ごとに閉じるので、curl は読み切れる）。次に `04_keepalive.py` の `send_response` で同じことをして、`curl -v -m 3 http://127.0.0.1:8004/` を実行する。何が起きるか。直し方は。
   - 答え: 段 3 は、閉じることで本文の終わりを知らせるので動く。段 4 は接続を開けたままなので、クライアントは本文の終わりを知れず、`no chunk, no close, no size. Assume close to signal end` と言って待ち続ける（`-m 3` で打ち切られる。`transcripts/05-exercise-no-content-length.txt`）。直し方は、長さを付けるか、chunked にするか、`Connection: close` で閉じるかのどれか。長さが先に分かるなら `Content-Length`、分からないなら chunked。
2. **h2 の前置きを受ける。** `curl -v --http2-prior-knowledge -m 3 http://127.0.0.1:8004/` を実行し、サーバーが受けた最初のバイト列を `nc` で再現する。アクセスログには何が出るか。
   - 答え: 前置きは `PRI * HTTP/2.0 CRLF CRLF SM CRLF CRLF`。リクエスト行として読むと、メソッドは `PRI`、対象は `*`、版は `HTTP/2.0` で、版の確認が対象の確認より先なので 505 になる（`transcripts/04-keepalive.txt`）。アクセスログは `error 505: only HTTP/1.0 and HTTP/1.1`。対象の確認を先にすると 400 になる。順序を入れ替えて、試験（`tests/test_steps.py` の `test_http_versions`）のどれが落ちるか読む。
3. **両方ある要求を通す。** `04_keepalive.py` の `if cl and te:` の 3 行を消したコピーを作り、`printf 'POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\nGET /smuggled HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' | nc -q 1 127.0.0.1 <ポート>` を送る。アクセスログは何行になるか。`Content-Length` で切る装置が手前にあれば、何が変わるか。
   - 答え: 2 行（`POST / 405` と `GET /smuggled 404`。`transcripts/06-exercise-lenient-cl-te.txt`）。奥のサーバーは、`Transfer-Encoding` で 1 本目の末尾を決めるので、2 つ目の要求が独立に処理される。手前の装置が `Content-Length: 4` で切ると、手前から見た 1 本目の本文は `0 CRLF CR` までで、残りの `LF GET /smuggled …` が「次の要求」に見える。手前は 1 つ（または別の）要求と数え、奥は 2 つと数える。この食い違いが、手前の検査を通らずに奥へ届く道になる。

## 試験

```bash
mise run handmade:test        # src/Python/wiki-handmade で uv run --locked python -I -m unittest discover -s tests
```

標準の `unittest` だけ（依存を足さない）。ソケットペアに要求を流して解析を直接試す部分と、各段を子プロセスで起動して実際に TCP で試す部分に分けた（ポートは `0`、終わったら `terminate()`）。

- 解析: 正常、行の途中で切れた入力、上限超え（414・431・413）、不正なリクエスト行・ヘッダー、版、`Content-Length` の不正な値、両方ある要求、タイムアウト（408。頭だけで本文が 0 バイトの要求も）。03・04 と、4.2 の本物のパーサ `handmade/http.py` の三つに同じ試験を当てる（S020 で足した。それまで `handmade/http.py` には、この解析の試験が当たっていなかった。段の写しだけに当たっていた）。検査を 1 つずつ消して、試験が落ちることも確かめた（`mise run handmade:test` では行わない。S020 の作業記録）。
- chunked: 既知の値（`4 CRLF Wiki CRLF 5 CRLF pedia CRLF 0 CRLF CRLF`）、往復、拡張とトレーラ、不正なサイズ。
- サーバー: 1 本の接続で 2 つの要求（同じソケットで返る）、1 回の送信に 2 つの要求、chunked の応答と要求、密輸の形、終了後にポートが閉じること。
- `steps/` と `tests/` の import が標準ライブラリだけであること（プランの完了の定義の確認と同じ）。

## 出典

確認日は 2026-12-10（URL を開いて確かめた範囲）。2026-12-17 に原文を読み直した節は、本文に日付を付けた。RFC 9112 は、2026-03 の RFC 9931（HTTP/1.1 の Upgrade と CONNECT の安全性。9112 を更新）に更新されている（rfc-editor.org の RFC 一覧、2026-12-17）。

RFC の STD 番号と刊行月（9112 は STD 99・2022-06、9110 は STD 97・2022-06）は、第 4 章のプラン（2026-12-09 に確認）による。この節で開いたのは本文。

- RFC 9112 HTTP/1.1（STD 99、2022-06）。2.2（メッセージの解析、先頭の空行）、3 章（リクエスト行、8000 オクテットの推奨、414）、3.2（Host が無い 1.1 の要求は 400）、5.1・5.2（フィールドの構文、obs-fold）、6.1・6.3（`Transfer-Encoding`、`Content-Length`、本文の長さ）、7.1（chunked）、9.3・9.5・9.6（持続的接続、失敗とタイムアウト、閉じる）、11.2（要求の密輸）: <https://www.rfc-editor.org/rfc/rfc9112.html>
- RFC 9110 HTTP Semantics（STD 97、2022-06）。6.6.1（`Date`）、7.8（`Upgrade`）、8.6（`Content-Length`）、9.1（GET と HEAD）、15.5.6（405 と `Allow`）、15.5.9（408）、15.5.14（413）、15.5.15（414）、15.6.2（501）、15.6.6（505）: <https://www.rfc-editor.org/rfc/rfc9110.html>
- RFC 6585 Additional HTTP Status Codes（2012-04）。5 章（431）: <https://www.rfc-editor.org/rfc/rfc6585.html>
- RFC 9293 TCP（STD 7、2022-08）。3.4.1 に「接続は 2 つのソケットの組で決まる」とある: <https://www.rfc-editor.org/rfc/rfc9293.html>
- Socket Programming HOWTO（Python 3.15.3 の文書）: <https://docs.python.org/3/howto/sockets.html>
- HTTP メッセージ（MDN）、HTTP/1.x のコネクション管理（MDN）、Content-Length ヘッダー（MDN）: <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Messages>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Connection_management_in_HTTP_1.x>、<https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Headers/Content-Length>

【未確認】

- 2026-12-17 に原文で確かめた: RFC 9110 の 9.1 は「All general-purpose servers MUST support the methods GET and HEAD. All other methods are OPTIONAL.」（コードは GET・HEAD・POST を扱うので、MUST を満たす）。RFC 9112 の 2.2 は、サーバーはリクエスト行の前の空行を少なくとも 1 つ無視することを SHOULD とする（段 3・4 のコードは 400 で、SHOULD に反する。S020 で `handmade/http.py` は 1 つ読み捨てるようにした）。
- 2026-12-17 に直した: 「RFC 9112 の 9.8（失敗とタイムアウト）」は節番号の誤り。失敗とタイムアウトは 9.5（9.8 は TLS Connection Closure）。9.5 は、サーバーは使っていない接続に時間切れを持つが「長さ（や有無）の要件は無い」とし、時間切れにするときは graceful close を SHOULD とする。5 秒・10 秒の値は、RFC に由来しない教材用の値。
- Windows 側のブラウザーから `127.0.0.1` のサーバーに届くか（WSL2 のネットワークの設定による）。この節では確かめていない。
