---
chapter: 4
section: 5
name: HTTP/2 と HTTP/3 の観察
state: wip
terms: [http-2, http-3, quic, hpack, qpack, alt-svc, head-of-line-blocking, udp]
---

# 4.5 HTTP/2 と HTTP/3 の観察（下書き）

状態: 下書き（S024、2026-12-23。S031 が同じ日に RFC の引用を本文と突き合わせた）。カードは `content/cards/04-web-protocols/` にある（第 4 章で 60 枚）。**ブラウザーでの観察は、まだ誰も行っていない**（8 章）。

## この節で学ぶこと

- 同じ応答を **HTTP/1.1・HTTP/2・HTTP/3** で出し、`curl -v` で並べて読む。版の決まり方（ALPN、事前の知識、`Upgrade`、`Alt-Svc`）。
- HTTP/2 の**接続の前置き**と**フレーム**を 1 枚ずつ見る。1 本の接続で複数の要求を同時に進める**多重化**。
- ヘッダー圧縮の **HPACK** と **QPACK** を、圧縮後のバイト数で比べる。
- HTTP/3 の下にある **QUIC**（UDP の上のストリーム）。
- 範囲外: WebSocket・WebTransport（第 16 章）、リバースプロキシでの h2・h3 の運用（第 18 章）、性能の測定（パケット損失を起こす実験はしていない）。

コードは [src/Python/proto-lab-h2h3/](../../../src/Python/proto-lab-h2h3/)（Hypercorn）。4.4 までの `handmade` は h2 も h3 も話せない（7 章で確かめる）。

## 用意するもの（確認日 2026-12-23、手元）

| 道具 | 版 |
| --- | --- |
| Hypercorn（`hypercorn[h3]`） | 0.18.0（[PyPI](https://pypi.org/project/hypercorn/)） |
| aioquic | 1.10.0（[PyPI](https://pypi.org/project/aioquic/)） |
| h2・hpack・hyperframe・pylsqpack | 4.4.1・4.2.0・6.2.1・1.2.1（`uv.lock`） |
| curl | 8.24.0（Homebrew。Features に `HTTP2`・`HTTP3`・`alt-svc`。nghttp2 1.71.0、ngtcp2 1.26.0、nghttp3 1.19.0） |
| Python | 3.15.2（uv） |

起動と証明書の作り方は [README](../../../src/Python/proto-lab-h2h3/README.md)。待ち受けは `127.0.0.1` だけ（TCP 8443 = TLS、TCP 8080 = 平文、UDP 8443 = QUIC）。通信はすべて手元で、外へは出していない。

観察の出力は `transcripts/15-h2h3-curl.txt`・`16-h2h3-multiplex.txt`・`17-h2h3-alt-svc.txt`・`18-h2-to-handmade.txt`。

## 1. 版はどう決まるか

HTTP の意味（メソッド、ステータスコード、ヘッダー）は版が変わっても同じで、変わるのは運び方。

| 版 | 下の層 | 始め方 | `transcripts/15` |
| --- | --- | --- | --- |
| HTTP/1.1 | TCP（+ TLS） | ALPN `http/1.1`、または何も合意しない | 2 |
| HTTP/2（`h2`） | TCP + TLS | ALPN `h2` | 3 |
| HTTP/2（`h2c`、事前の知識） | TCP | クライアントが、相手は h2 を話すと知っていて、いきなり前置きを送る | 5 |
| HTTP/3 | UDP + QUIC（TLS 1.3 込み） | QUIC のハンドシェイクで ALPN `h3` | 4 |

- **TLS 上の h2 は ALPN で決める。** RFC 9113 の 3.2。合意したあと、両側が接続の前置きを送る（MUST）。
- **事前の知識**（RFC 9113 の 3.3）は、平文の TCP で前置きから始める。
- **`Upgrade: h2c` は非推奨。** RFC 9113 の 3.1 は、この使い方は広く使われず、この文書で非推奨にしたと書く（"This usage was never widely deployed and is deprecated by this document."）。同 8.6 は、HTTP/2 は `101 Switching Protocols` を持たないと書く。手元では `curl --http2 http://…` が `Upgrade: h2c` を送り、Hypercorn 0.18.0 は `101` で切り替えた（`transcripts/15` の 6）。古い方式をまだ受ける実装がある、という例。
- **HTTP/3 は ALPN `h3`**（RFC 9114 の 3.2）。

`curl -v` の `> GET / HTTP/2` という行は、curl が読みやすく直した表示で、線の上を流れるのはテキストではなく次の章のフレーム。

## 2. 接続の前置きとフレーム

h2 のクライアントは、最初に 24 オクテットの固定の並び `PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n` を送り、続けて `SETTINGS` フレームを送る（RFC 9113 の 3.4。`SETTINGS` は空でもよい）。サーバーの前置きは `SETTINGS`。HTTP/1.1 のサーバーがこれを受けると、`PRI * HTTP/2.0` という知らない版のリクエスト行に見える（7 章で実際に見る）。

そのあとは、すべてが**フレーム**。先頭は 9 オクテットで、Length（24 ビット）、Type（8）、Flags（8）、予約（1）、Stream Identifier（31）の順（RFC 9113 の 4.1）。ストリーム 0 は接続全体の用（`SETTINGS`、`GOAWAY` など）。

`frames.py`（`h2` ライブラリを使う小さなクライアント）で、平文の 8080 に 3 つの要求を同時に送った（`transcripts/16` の 2）。

```text
> connection preface b'PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n'
> Settings     stream=0 length=42  flags=-
> Headers      stream=1 length=29  flags=END_HEADERS,END_STREAM
> Headers      stream=3 length=13  flags=END_HEADERS,END_STREAM
> Headers      stream=5 length=5   flags=END_HEADERS,END_STREAM
...
< Headers      stream=5 length=84  flags=END_HEADERS
< Data         stream=5 length=34  flags=-
< Data         stream=5 length=0   flags=END_STREAM
```

- リクエスト行は無い。メソッドやパスは、`:method`・`:path` のような `:` で始まる**擬似ヘッダー**として `HEADERS` に入る（RFC 9113 の 8.3）。
- 本文の終わりは `Content-Length` や chunked ではなく、`END_STREAM` フラグで分かる（同 8.1）。

## 3. ストリームの多重化

**ストリーム**は、1 本の接続の中の、独立した双方向のフレームの並び（RFC 9113 の 5）。クライアントが開く番号は奇数、サーバーは偶数（5.1.1）。`frames.py` の 1・3・5 がそれ。

`/delay/1000`（1 秒待つ）を先に、`/delay/0` を後に、同時に頼んだ（`transcripts/16` の 1）。

| 版 | 接続 | `/delay/0` の時間 |
| --- | --- | --- |
| HTTP/1.1 | 2 本（要求ごとに 1 本） | 0.008 秒 |
| HTTP/2 | 1 本（`Multiplexed connection found`） | 0.009 秒 |
| HTTP/3 | 1 本 | 0.016 秒 |

時間は 1 回ずつの値で、版の速さの比較ではない。読むのは、**1 本の接続でも、後から頼んだ速い応答が、遅い応答を待たない**こと。HTTP/1.1 は 1 本の接続では応答を要求の順に返すので、同時に進めるには接続を増やす。

**HoL ブロッキング**（先頭が詰まると後ろが進めない）には 2 段ある。

- HTTP の層: HTTP/1.1 の問題。RFC 9113 の 1 は、パイプラインは一部しか解決せず、アプリケーション層の HoL ブロッキングが残ると書く。h2 の多重化がこれを解く。
- TCP の層: h2 は 1 本の TCP に全部を載せる。RFC 9114 の 1.1 は、TCP は多重化を知らないので、パケットが 1 つ失われると全部の要求が止まると書く。h3 は、信頼性をストリームごとにする QUIC に載せて解く（1.2）。

後者は、手元では**観察していない**（パケットを落とす実験をしていない）。

## 4. ヘッダーの圧縮: HPACK と QPACK

HTTP は要求のたびに似たヘッダーを繰り返す（RFC 7541 の 1）。h2 は **HPACK**（RFC 7541）、h3 は **QPACK**（RFC 9204）で縮める。どちらも次の 3 つを使う。

- **静的表**: よく出る名前と値を、仕様が番号で決めた表。HPACK は 61 件（RFC 7541 の付録 A）、QPACK は 99 件（番号 0〜98。RFC 9204 の付録 A）。
- **動的表**: この接続で送ったものを覚え、次は番号で指す。
- **ハフマン符号**: 文字列は、そのまま送るか、ハフマン符号で縮めて送るかを選べる（RFC 7541 の 5.2。符号の表は付録 B）。

`frames.py` の要求の `HEADERS` は 29 → 13 → 5 バイト、応答は 84 → 9 → 6 バイト。2 件目以降が小さいのは、`:authority` や `server`・`alt-svc` を番号で指せるため。`curl -v` は復号したあとのヘッダーを表示するので、圧縮は見えない。

同じヘッダー 5 件を 3 回圧縮した比較（`sizes.py`。通信なし。`transcripts/16` の 3）。

| 回 | HPACK | QPACK（静的表だけ） | QPACK（動的表を許す） |
| --- | --- | --- | --- |
| 1 | 19 B | 22 B | 22 B |
| 2 | 5 B | 22 B | 7 B + エンコーダストリーム 17 B |
| 3 | 5 B | 22 B | 7 B |

**なぜ QPACK が要るか。** HPACK は、すべてのストリームのヘッダーが送った順に届くことを前提にする。QUIC はストリームをまたぐ順序を保証しないので、HPACK をそのまま使うと HoL ブロッキングが起きる（RFC 9204 の 1）。QPACK は、表の更新を専用の単方向ストリーム（エンコーダとデコーダ）で送り（同 2）、まだ届いていない項目を指すヘッダーは、そのストリームだけが待つ（同 2.1.2）。動的表は、相手が `SETTINGS`（`SETTINGS_QPACK_MAX_TABLE_CAPACITY`。既定は 0）で許した容量の範囲でしか使えない（同 3.2.3、5）。表の 3 列目と 4 列目の違いがそれ。

汎用の圧縮（DEFLATE）を使わないのは、圧縮後の長さから中身を探る攻撃（CRIME）があったため（RFC 7541 の 1 と 7.1）。

## 5. QUIC

**QUIC**（RFC 9000、2021-05）は、UDP の上の、暗号化された汎用のトランスポート。TCP + TLS + h2 のストリームにあたる仕事を引き受ける。

- **ストリームがトランスポートの機能。** 番号の下 2 ビットが、開いた側と向きを表す。`0x00` はクライアントが開く双方向（RFC 9000 の 2.1）。HTTP/3 の要求はこの双方向ストリーム 1 本を使い切る（RFC 9114 の 4.1・6.1）。`curl` の `[HTTP/3] [0]` は、そのストリーム 0。
- **ハンドシェイクに TLS を組み込む**（RFC 9000 の 7）。TLS の記録の層は使わず、ハンドシェイクのメッセージを QUIC が直接運ぶ（RFC 9001 の 3）。TLS 1.3 より古い版は使えない（同 4.2。クライアントは提案してはならない、MUST NOT）。`curl` の出力でも `TLSv1.3` と `X25519MLKEM768` が出る。
- **接続の移行。** 接続を IP アドレスとポートではなく接続 ID で見分けるので、ネットワークが変わっても続けられる（RFC 9000 の 1、9）。手元では観察していない。
- HTTP/3 の側は、双方が制御ストリーム（単方向）を 1 本開き、そこで `SETTINGS` を送る（RFC 9114 の 6.2.1、7.2.4）。

`--http3-only` の前に `::1` の拒否が出るのは、サーバーが `127.0.0.1` だけで待っているため。

## 6. HTTP/3 の見つけ方: Alt-Svc と HTTPS レコード

`https://` の URL からは、相手が h3 を話すか分からない。クライアントがいきなり QUIC を試してもよい（RFC 9114 の 3.1 は MAY）が、知らせる方法が 2 つある。

**Alt-Svc**（RFC 7838）: 一度 TCP でつながったあと、応答ヘッダーで「同じ資源は、この方式・ポートでも受ける」と知らせる。Hypercorn は QUIC を開くと `alt-svc: h3=":8443"; ma=3600` を付ける。`ma` は覚えてよい秒数（省くと 24 時間。RFC 7838 の 3.1）。クライアントは、代わりの宛先がそのオリジンのものだと、証明書などで確かめる（同 2.1。MUST）。

```text
1 回目: ALPN: server accepted h2 → < HTTP/2 200
        * Added alt-svc: localhost:8443 over h3
2 回目: > GET / HTTP/3          → < HTTP/3 200
```

（`transcripts/17`。`curl --alt-svc <ファイル>` が覚え書き）

**HTTPS レコード**（RFC 9460。4.4 の `dns-https-record`）: **接続の前に** DNS で知らせる。`transcripts/13` の 2 では `example.com` が `alpn=h3,h2` を返していた。これを読むクライアントは、最初の 1 回目から h3 を試せる。RFC 9460 の 9 は、HTTPS レコードは Alt-Svc の考え方と並ぶもので、`alpn` の既定は `http/1.1` だけだと書く。両方を使うクライアントは、Alt-Svc の宛先の HTTPS レコードも引き、両方に合うようにつなぐ（9.3、SHOULD）。`curl` や手元のサーバーを HTTPS レコードと組み合わせる観察は、DNS を立てる必要があり、行っていない。

## 7. h2 を話せないサーバーに h2 を選ばせる（4.4 の小演習 3）

`handmade` は変えずに、ALPN だけを `["h2", "http/1.1"]` に差し替えて起こした（`transcripts/18`。差し替えの 8 行も載せた）。

| 当て方 | 結果 |
| --- | --- |
| `curl --http2 https://…` | `ALPN: server accepted h2` のあと、前置きを送る → `Connection reset by peer`（終了コード 56） |
| `curl --http1.1 https://…` | 200 |
| `curl --http2-prior-knowledge http://…` | `expected SETTINGS frame`、`PROTOCOL_ERROR`（終了コード 16） |
| `curl --http2 http://…`（`Upgrade: h2c`） | `Upgrade` を無視して `HTTP/1.1 200` |

- サーバーの記録は、前の 2 件とも `error 505: only HTTP/1.0 and HTTP/1.1`。前置きの 1 行目をリクエスト行として読んだ。
- TLS の側で 505 が curl に届かず、リセットに見えたのは、`handmade` が残りの受信データを読まずに閉じたためと考えられる【未確認: パケットは取っていない】。
- **ALPN で名乗るのは約束**。話せないプロトコルを名乗ると、クライアントは別の版に戻らず、接続ごと失敗する。
- `Upgrade` は、サーバーが知らなければ無視されて HTTP/1.1 で続く（断りなく下がれる）。

## 8. ブラウザーでの観察（ユーザーが行う）

**エージェントはブラウザーを使わない。** 次はすべて【未確認: ブラウザーでの観察はユーザーが行う】。

| 見るもの | 場所 |
| --- | --- |
| 公開サイトを開き、応答の版（`h2`・`h3`）を見る | 開発者ツールの Network の Protocol 列 |
| `https://localhost:8443/` を開いたときの版。自己署名の証明書で h3 に移るか | 同上（再読み込みを含む） |
| Windows のブラウザーから、WSL の `127.0.0.1` の UDP に届くか | 同上 |

## 小演習

1. **フレームを読む。** `uv run --locked python -I frames.py 8080 /delay/500 / /nothing` を実行する前に、応答の `HEADERS` が返るストリームの順を予測する（答え: 3 と 5 が先、1 が最後。番号ではなく、用意できた順）。
2. **圧縮を崩す。** `sizes.py` の `:path` を 3 回とも違う値に変えると、2 回目以降の大きさはどうなるか、予測してから実行する（答え: 変わった値の分だけ大きくなる。表にある名前と値は番号のまま）。
3. **Alt-Svc を消す。** `transcripts/17` の 2 回のあと、覚え書きのファイルを消して同じ `curl` を実行すると、版はどうなるか（答え: h2 に戻る）。

## 試験

```bash
mise run h2h3:test   # h1.1（TLS）、h2（ALPN）、h2c と平文の h1.1、h3 の 4 件
```

サーバーを `127.0.0.1` の空きポートで起こす。クライアントは `curl` を使わず、`http.client`・`h2`・`aioquic`（CI の `curl` が HTTP/3 に対応しているとは限らないため）。h2 と h3 は、後から頼んだ `/` が `/delay/500` より先に終わることも見る。

## 出典

確認日は 2026-12-23。`.txt` の本文を取得し、挙げた節を読んで突き合わせた（全文は読んでいない。1 か所ごとの結果は `doc/research/web-proto-source-check-2026-12-23.md`）。どれも廃止・更新されていない（rfc-editor.org の JSON）。

- RFC 9113 HTTP/2: <https://www.rfc-editor.org/rfc/rfc9113.txt>（1、3.1〜3.4、4.1、4.3、5、5.1.1、6.5、8.1、8.3、8.6）
- RFC 9114 HTTP/3: <https://www.rfc-editor.org/rfc/rfc9114.txt>（1.1、1.2、2、3.1、3.1.1、3.2、4.1、4.2、6.1、6.2.1、7.2.4）
- RFC 9000 QUIC（2021-05）: <https://www.rfc-editor.org/rfc/rfc9000.txt>（1、2、2.1、7、9）
- RFC 9001 Using TLS to Secure QUIC（2021-05）: <https://www.rfc-editor.org/rfc/rfc9001.txt>（3、4.2）
- RFC 9204 QPACK: <https://www.rfc-editor.org/rfc/rfc9204.txt>（1、2、2.1.2、3.2.3、5、付録 A）
- RFC 7541 HPACK: <https://www.rfc-editor.org/rfc/rfc7541.txt>（1、2.3、5.2、7.1、付録 A、付録 B）
- RFC 7838 Alternative Services: <https://www.rfc-editor.org/rfc/rfc7838.txt>（2.1、3、3.1）
- RFC 9460 SVCB と HTTPS レコード: <https://www.rfc-editor.org/rfc/rfc9460.txt>（7.1、9、9.3）

【未確認】

- ブラウザーでの観察の全部（8 章）。
- TCP の層の HoL ブロッキングと、QUIC での違いの実測（パケットを落とす実験をしていない）。
- QUIC の接続の移行の実際の挙動。
- 7 章の `Connection reset by peer` の原因。
- 線の上の QUIC のパケットと HTTP/3 のフレーム（`frames.py` にあたる観察は h2 だけ。QPACK の大きさは `sizes.py` の計算で、通信から取ったものではない）。

## English summary

Section 4.5 serves the same tiny ASGI response over HTTP/1.1, HTTP/2 (`h2` and `h2c`) and HTTP/3 with Hypercorn (`src/Python/proto-lab-h2h3/`), all on `127.0.0.1`. It compares `curl -v` output, shows the HTTP/2 connection preface and frames one by one with a small `h2`-based client, shows that a fast response overtakes a slow one on a single connection (h2 and h3) while HTTP/1.1 opens two, compares HPACK and QPACK output sizes, follows `Alt-Svc` from h2 to h3 with curl, and relates it to the DNS HTTPS record of 4.4. It also shows what happens when the hand-made HTTP/1.1 server advertises `h2` via ALPN. Browser observations and packet-loss experiments are marked unconfirmed.
