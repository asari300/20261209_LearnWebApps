# 第 16 章 リアルタイム通信 — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・ポート）、第 4 章（`src/Python/wiki-handmade/` の HTTP/1.1 サーバ）、第 8 章（`wiki-fastapi` の L2）、第 12 章（`wiki-phoenix` の L2）、第 2・3 章（用語とカード）
- 見積もり: 節 6 個、セッション 7 回

## 1. ねらい

- WebSocket の開始（`Upgrade` と `101`、`Sec-WebSocket-Accept` の計算）とフレーム（FIN・opcode・マスク・長さ）を、生のバイト列で読み書きできる。
- ping と pong、close のコード、再接続（指数バックオフとジッタ）、バックプレッシャーを、自分のコードで起こして説明できる。
- WebSocket・SSE・ロングポーリング・WebTransport・WebRTC の向き不向き（方向、HTTP との関係、プロキシの通りやすさ、順序と信頼性）を比べて選べる。
- WebSocket の認証（Cookie と `Origin` の検査、CSWSH、チケット方式）と、複数台への拡張（Pub/Sub、接続の固定）の考え方が分かる。
- Phoenix の Channels・PubSub・Presence・LiveView と、Starlette の素の WebSocket＋自前のハブの違いを、同じ L4 の機能で比べて言える。

## 2. 範囲

やること: RFC 6455（開始、フレーム、ping/pong、close）、RFC 7692（permessage-deflate）の観察、RFC 8441・9220（HTTP/2・HTTP/3 の上の WebSocket、拡張 CONNECT）の読み物、WHATWG WebSockets と `WebSocketStream`、SSE（HTML の EventSource、`Last-Event-ID`）、ロングポーリング、WebTransport の手元での観察、WebRTC の DataChannel を触る程度、Socket.IO・Phoenix Channels・LiveView の比較、共通お題の L4、CRDT（Yjs）の発展。

やらないこと（持ち主）:

- HTTP/1.1〜3 と TLS そのもの（第 4 章）。この章は `Upgrade` から先。
- リバースプロキシ越しの WebSocket（`proxy_set_header Upgrade`、タイムアウト、接続の固定の設定）（第 18 章）。この章は「なぜ要るか」と手元の 2 台の再現まで。
- Cloudflare の Durable Objects と WebSocket Hibernation（第 21 章。ユーザーが主導で確認）。
- ログインとセッション（第 14 章）。L4 はログイン無しで、`Origin` の検査だけを必須にする。
- LiveView の画面づくり全般と L2 のフォーム（第 12 章）。負荷試験の数値（第 26 章）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（確認日 2026-12-09） |
| --- | --- | --- | --- |
| 16.1 生の WebSocket | `wiki-handmade` に `handmade/ws.py`（開始、フレームの組み立てと解読、マスク、分割、ping/pong、close）と `steps/05_ws_echo.py`・`06_ws_chat.py` | `Sec-WebSocket-Key` と GUID の SHA-1、opcode、マスクの理由、長さの 3 段（7・16・64 ビット）、close の手順とコード | Python 3.14.7（手元）、`socket`・`hashlib`・`base64`・`struct`、RFC 6455。検査用のクライアントは websockets 17.4（dev だけ）と curl 8.18.0（`ws` 対応） |
| 16.2 運用の勘所 | `steps/07_ws_robust.py`（心拍、送信の待ち行列の上限、`Origin` の許可表）、`static/reconnect.js`（指数バックオフ＋ジッタ） | 死んだ接続の検出、1006 と 1001・1008・1009・1011・1013、遅いクライアントへの対処、CSWSH、トークンを URL に載せる害 | 同上、WHATWG WebSockets（2026-11-12 更新） |
| 16.3 SSE とロングポーリング | `steps/08_sse.py`・`09_longpoll.py`、同じ「時刻を配る」お題を 3 方式で並べる `static/compare.html` | `text/event-stream` の形、`id` と `Last-Event-ID`、`retry`、HTTP/1.1 の接続数の上限と HTTP/2 での解消、ロングポーリングの往復 | HTML Living Standard の server-sent events、標準ライブラリだけ |
| 16.4 L4（FastAPI） | `src/Python/wiki-fastapi/` に `realtime.py`（slug ごとの部屋、閲覧人数、更新の配信）と `static/live.js` | ASGI の WebSocket、`asyncio.Queue(maxsize=32)` による背圧、L2 の書き込みからの配信、1 プロセスの限界 | fastapi 0.166.0、starlette 1.10.0、uvicorn 0.56.0、websockets 17.4 |
| 16.5 L4（Phoenix） | `src/Elixir/wiki-phoenix/` に `TermLive.Show`（LiveView）、`WikiWeb.Presence`、`Phoenix.PubSub.broadcast` を L2 の更新に足す。2 ノードの再現手順 | Channels の上の LiveView、Presence（CRDT による在席の合意）、分散 Erlang 上の PubSub（PG アダプタ）、接続の固定が要らない理由と要る場合 | phoenix 1.8.17（2026-11-20）、phoenix_live_view 1.2.16（2026-12-09）、phoenix_pubsub 2.4.1、bandit 1.15.0、Elixir 1.18.3・OTP 27（手元。phoenix は Elixir `~> 1.15`） |
| 16.6 ほかの通信路と共同編集 | `src/Python/proto-lab-h2h3/` に WebTransport のエコー、`src/TypeScript/rt-lab/`（WebRTC の DataChannel を 1 ページ 2 接続で、Socket.IO の観察、Yjs＋y-websocket の共同編集の発展） | WebTransport（ストリームとデータグラム、`serverCertificateHashes`）、RFC 8441・9220 の拡張 CONNECT、WebRTC の ICE と DataChannel、Socket.IO のフォールバックと ack、CRDT | aioquic 1.9.3（第 4 章と共有）、socket.io 4.8.4、yjs 13.6.33、y-websocket 3.1.0、ws 8.23.1、WebTransport の W3C CR Snapshot（2026-07-30） |

置き場所（案）:

```text
src/Python/wiki-handmade/          # 第 4 章のもの。標準ライブラリだけの条件を守る
  handmade/ws.py, handmade/sse.py
  steps/05_ws_echo.py … 09_longpoll.py
  static/{reconnect.js,compare.html}
  tests/test_ws_frames.py          # RFC 6455 の例（dGhlIHNhbXBsZSBub25jZQ== → s3pPLMBiTxaQ9kYGzzhZRbK+xOo=）
src/Python/wiki-fastapi/realtime.py, static/live.js, tests/test_realtime.py
src/Elixir/wiki-phoenix/lib/wiki_web/{live/term_live/show.ex,presence.ex}
src/TypeScript/rt-lab/             # pnpm。WebRTC・Socket.IO・Yjs の観察
spec/wiki/tests/l4_realtime.py     # Playwright（第 0 章のセッションが入れる）
content/chapters/16-realtime/{transcripts/,diagrams/}
content/cards/16-realtime/
```

観察の起動: `uv run python steps/05_ws_echo.py --port 8004`、`curl -v --no-buffer ws://127.0.0.1:8004/ws`（開始の要求と `101` を `transcripts/` に保存）。フレームは `handmade/ws.py --dump` で 16 進表示する。

## 4. 共通お題との関係

L4 を FastAPI と Phoenix の 2 個で作る。

- 選んだ理由: Phoenix は Channels・PubSub・Presence・LiveView が標準で揃い、複数ノードも追加の部品なしで手元で再現できる（上位の仕組みの代表）。FastAPI（Starlette）は WebSocket を素のメッセージで渡すだけなので、部屋・人数・背圧・配信を自分で書く（生の WebSocket の代表）。第 8 章の提案（L4 は FastAPI）とも合う。Hono（第 7 章の提案）は小演習 5 に回す。
- 機能: 詳細ページ `/terms/{slug}` を開いている接続の数を `<span id="viewers">` に出す（自分を含む）。別の接続や JSON API で用語が更新されたら、再読み込みなしで `#term-title`・`#term-summary`・`#term-body` を差し替え、`<p id="live-status">` に「更新されました」を出す。削除なら `#live-status` に「削除されました」。
- FastAPI の通信路（実装ごとの約束、契約外）: `GET /ws/terms/{slug}`（WebSocket）。サーバ → クライアントは JSON のテキストフレームで `{"type":"presence","count":2}`、`{"type":"updated","term":{…L1 の JSON と同じ…}}`、`{"type":"deleted","slug":"…"}`。`Origin` が自分以外なら開始を 403 で断る。待ち行列があふれたら close 1013。
- Phoenix は LiveView の通信路（`/live/websocket`）をそのまま使い、契約は DOM でだけ縛る。

### 4.1 契約テスト（L4）

Hurl は WebSocket を扱えない見込み（【未確認】）なので、L4 は Playwright（Python）で書き、`run.py test` が L2 の後に `l4` を回す（`app.toml` に `levels = ["l4"]` を書いた実装だけ）。

1. 空きポートで実装を起動。`seed.test.json` の `cors` を対象にする。
2. 1 つの Chromium で 2 つの `browser.new_context()` を開き、A と B が `/terms/cors` を開く。
3. A と B の `#viewers` が 2 秒以内に `2` になる。B を閉じると A が 2 秒以内に `1` になる。
4. 第三者として `PUT /api/terms/cors`（`summary` を一意の文字列に）を送る。A の `#term-summary` が 2 秒以内にその文字列になり、`page.reload` は呼ばない（`window.__marker` を入れておき、残っていることで確かめる）。
5. `/terms/http` を開いた C は人数も更新も受けない（部屋の分離）。`DELETE` 後に A の `#live-status` が削除を示す。
6. 結果を `spec/wiki/results/<id>.json` の `level` に `L4` として記録する。

FastAPI はこれに加えて `tests/test_realtime.py`（websockets のクライアントで 2 接続、他オリジンの 403、背圧の 1013）を持つ。

## 5. ポータルへの載せ方

- タイトル: 開いたままの通信路 — WebSocket・SSE・WebTransport
- 概要（52 字）: ソケットから WebSocket を自作し、同じ用語を見る人数と編集の即時反映を FastAPI と Phoenix で作る。
- サムネイル: 2 つのブラウザ窓に同じ用語を開き、`#viewers` が 2、片方の更新がもう片方に出た瞬間を Playwright で撮る。
- タグ: `realtime`、`websocket`、`sse`、`phoenix`、`fastapi`
- 島の案 1: 「WebSocket フレーム分解器」。16 進のバイト列を貼ると FIN・opcode・MASK・長さ・マスク鍵・本文に色分けし、マスクを外した本文を出す（ブラウザだけで動く）。
- 島の案 2: 方式の比較表（方向、HTTP のどの版の上か、ブラウザ対応、プロキシ、順序と信頼性）を、`transcripts/` の記録へリンクして並べる。

## 6. 用語の候補

| slug | 日本語名 | slug | 日本語名 |
| --- | --- | --- | --- |
| `websocket` | WebSocket | `websocket-handshake` | WebSocket の開始ハンドシェイク |
| `http-upgrade` | Upgrade ヘッダ | `http-101` | 101 Switching Protocols |
| `websocket-frame` | WebSocket のフレーム | `websocket-masking` | フレームのマスク |
| `websocket-close-code` | close のコード | `ping-pong` | ping と pong（心拍） |
| `permessage-deflate` | permessage-deflate | `extended-connect` | 拡張 CONNECT |
| `websocket-over-http2` | HTTP/2 の上の WebSocket | `websocket-over-http3` | HTTP/3 の上の WebSocket |
| `websocketstream` | WebSocketStream | `cswsh` | クロスサイト WebSocket ハイジャック |
| `backpressure` | バックプレッシャー | `exponential-backoff` | 指数バックオフ |
| `jitter` | ジッタ | `server-sent-events` | SSE |
| `last-event-id` | Last-Event-ID | `long-polling` | ロングポーリング |
| `webtransport` | WebTransport | `http-datagram` | HTTP データグラム |
| `webrtc` | WebRTC | `rtc-datachannel` | DataChannel |
| `ice` | ICE | `pub-sub` | Pub/Sub |
| `sticky-session` | 接続の固定 | `presence` | 在席（Presence） |
| `phoenix-channels` | Phoenix Channels | `phoenix-liveview` | Phoenix LiveView |
| `phoenix-pubsub` | Phoenix.PubSub | `socket-io` | Socket.IO |
| `crdt` | CRDT | `yjs` | Yjs |
| `asgi-websocket` | ASGI の WebSocket | `fan-out` | ファンアウト |

関係の例:

- `websocket` 前提 `http-upgrade`（HTTP/1.1）。`websocket` 仕様 RFC 6455。
- `websocket-over-http2` 前提 `extended-connect`、前提 `http-2`。`websocket-over-http3` 前提 `http-3`。
- `server-sent-events` 代替 `websocket`（一方向で足りるとき）。`long-polling` 代替 `server-sent-events`。
- `webtransport` 前提 `http-3`、関連 `quic`。`presence` 関連 `crdt`。
- `phoenix-liveview` 上位 `phoenix-channels`。`sticky-session` 関連 `pub-sub`。

## 7. Anki のカードの例

目標は 50 枚（穴埋め 34、穴埋め選択 16）。

```yaml
- id: Z-RT-001
  topics: [websocket-handshake]
  text: WebSocket の開始で、サーバは Sec-WebSocket-Key に固定の GUID を連結し、[[SHA-1]]のハッシュを Base64 にして Sec-WebSocket-Accept で返す。
- id: Z-RT-002
  topics: [websocket-masking]
  text: RFC 6455 では、[[クライアント]]からサーバへ送るフレームは必ずマスクする。
- id: Z-RT-003
  topics: [websocket-over-http2]
  text: HTTP/2 の上で WebSocket を始める方法を定めた RFC は[[8441]]である。
- id: S-RT-001
  topics: [websocket-close-code]
  question: close フレームを受けずに接続が切れたことを表し、フレームでは送ってはならない close のコードは[[]]である。
  choices: ["1000", "1001", "1006", "1011"]
  answer: 3
- id: S-RT-002
  topics: [server-sent-events]
  question: SSE で再接続したブラウザが、最後に受けたイベントの id を送る要求ヘッダは[[]]である。
  choices: [Last-Event-ID, If-None-Match, Sec-WebSocket-Key, Retry-After]
  answer: 1
```

## 8. 小演習の案

1. `ws.py` に 126 バイト以上の本文（16 ビットの長さ）と分割フレーム（FIN=0 と継続 opcode 0）を通す処理を足す。確認: `tests/test_ws_frames.py` の該当の試験が通り、websockets のクライアントが 70 KB を往復できる。
2. 心拍を止めたサーバで、クライアントの通信路を `kill -STOP` で黙らせ、接続が残り続けることを `ss -tn` で見る。ping の間隔 20 秒・待ち 10 秒を足して、30 秒以内に切れることを確かめる。
3. `reconnect.js` の遅延を「固定 1 秒」から「最大 30 秒の指数バックオフ＋全幅ジッタ」に直し、サーバを止めて試行の時刻を Console に記録する。
4. FastAPI の `realtime.py` で、受け取らないクライアント（読み込みを止めたテスト用のクライアント）があると他の部屋員の配信が遅れることを再現し、待ち行列の上限と close 1013 で直す。
5. Hono（第 7 章）に同じ `/ws/terms/{slug}` の約束を実装し、`tests/test_realtime.py` を URL だけ変えて当てる（解答例は `src/TypeScript/wiki-hono/` の差分）。

## 9. 前提と環境

- 手元で確認済み（2026-12-09）: Python 3.14.7、curl 8.18.0（Protocols に `ws`・`wss`）、Elixir 1.18.3・OTP 27、Hex 2.7.0、node 24・pnpm（第 0 章が mise で Node 26 に揃える）。
- 無いもの: redis（FastAPI を複数プロセスにしたときのブローカー）、nginx（接続の固定。第 18 章）、HTTP/3 対応の curl。
- 複数台: Phoenix は `PORT=4001 elixir --sname a -S mix phx.server` と `PORT=4002 … --sname b` を手元で 2 つ立て、`Node.connect/1` で結び、A に繋いだ人と B に繋いだ人の人数と更新が揃うことを見る（PG アダプタ、追加の部品なし）。FastAPI は 2 プロセスで人数が食い違うことを見せるところまでにし、Redis の Pub/Sub で直す手順は文書だけ書く。
- WebTransport: 手元の証明書（有効 14 日以下、ECDSA）のハッシュを `serverCertificateHashes` に渡し、aioquic の例のサーバ（`http3_server.py`、リポジトリから取得）で受ける。
- RAM 7 GB: 同時に動かすのは実装 1 個（Phoenix の 2 ノードは各 150 MB 程度の見込み【未確認】）と Chromium 1 個。Playwright は 1 ブラウザに 2〜3 コンテキストで、タブを増やさない。

エージェントができること:

- uv・mix・pnpm での依存の追加、`127.0.0.1` での起動、curl・websockets・Playwright（ヘッドレス Chromium）での観察と試験、自己署名の証明書の生成（出力は `log/local/certs/`）。

ユーザーが行うこと:

- Windows 側のブラウザでの観察（開発者ツールの Network の WS タブのフレーム、`chrome://webrtc-internals`、Safari・Firefox での WebTransport）とスクリーンショット。
- Redis の導入（sudo か mise の可否による）を FastAPI の複数プロセスで試す場合。
- Cloudflare の Durable Objects での WebSocket（第 21 章）。

## 10. セッション分割

| 順 | `<topic>` 候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `rt-ws-handmade` | 16.1。`ws.py`、`steps/05`・`06`、フレームの試験、カード 15 枚 | 第 4 章の 4.1 の後。単独 |
| 2 | `rt-robust-sse` | 16.2・16.3。心拍・背圧・`Origin`・再接続、SSE とロングポーリング、比較ページ | 1 の後 |
| 3 | `rt-l4-contract` | 4.1 の `l4_realtime.py` と `run.py` の `l4`（第 0 章の規則で `spec/wiki/` を変える） | 第 0 章の 0.4 の後。1・2 と並行可 |
| 4 | `rt-l4-fastapi` | 16.4 | 3 と第 8 章の `wiki-fastapi`（L2）の後 |
| 5 | `rt-l4-phoenix` | 16.5、2 ノードの記録 | 3 と第 12 章の `wiki-phoenix`（L2）の後。4 と並行可（同時に起動しない） |
| 6 | `rt-lab-transports` | 16.6。WebTransport、WebRTC、Socket.IO、Yjs（発展） | 1 の後。いつでも |
| 7 | `rt-review` | 用語の参照、カードの解き直し、解説の通し読み、島、サムネイル | 最後 |

## 11. 完了の定義

- `wiki-handmade` が標準ライブラリだけ（第 4 章の `ast` の検査が成功し、`dependencies` が空）。
- `uv run pytest tests/test_ws_frames.py` が通る。RFC 6455 の 1.3 節の例のキーで Accept が一致し、マスクあり・なしの 7・16・64 ビット長、分割、ping への pong、close の往復を試す。
- websockets 17.4 のクライアントで `steps/06_ws_chat.py` に 2 接続し、片方の送信がもう片方に届く（試験に含める）。
- `mise run wiki:test src/Python/wiki-fastapi` と `mise run wiki:test src/Elixir/wiki-phoenix` の結果の `level` が `L4`。L4 の実行は 1 回 60 秒以内。
- FastAPI の `tests/test_realtime.py` が通る（他オリジンの開始が 403、待ち行列あふれで 1013）。
- 終了後に待ち受けのポートと Chromium のプロセスが残らない（`ss -ltn` と `pgrep -f chrom` が空）。
- `ruff check`・`ruff format --check`・`mix format --check-formatted`・`mix compile --warnings-as-errors` が通る。
- `transcripts/` に `curl -v` の開始、`--dump` のフレーム、SSE の `curl -N` 出力、Phoenix の 2 ノードの記録があり、先頭に道具の版と日付がある。WebTransport はエージェントが取れた範囲と、ユーザーのブラウザに任せた範囲を分けて書く。
- ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カードの検証の ERROR が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: 契約に L4 の DOM（`#viewers`・`#live-status`）と更新の期限（2 秒）を足し、`run.py` に Playwright で回す `l4` の段と `app.toml` の `levels` を足してほしい（3 番のセッションで、第 0 章の規則に従って作業する）。Hurl が WebSocket を扱えるかの確認も頼む。
- 第 4 章へ: `handmade/server.py` が接続を手放せる口（要求を解析したあと、ソケットを WebSocket の処理に渡す）を用意してほしい。4.1 の `Upgrade` と `101` の段落からこの章へリンクする。
- 第 8 章へ: `wiki-fastapi` の L2 の書き込みを 1 か所の関数に集め、更新の通知を差し込める形にしてほしい。
- 第 12 章へ: `wiki-phoenix` の置き場（`src/Elixir/wiki-phoenix/`）とポートを決めてほしい。詳細ページを LiveView にするか（L4 がそのまま乗る）、コントローラのままにするかを相談したい。第 5 章から頼まれた「LiveView と Turbo Streams の通信路」の解説はこの章の 16.5 で受ける。
- 第 7 章へ: Hono の WebSocket は小演習 5 で使う。
- 第 18 章へ: nginx・Caddy の WebSocket の代理（`Upgrade` の転送、読み取りのタイムアウト、`ip_hash` などの固定）を、この章の FastAPI 2 プロセスと Phoenix 2 ノードを題材にして受け持ってほしい。
- 第 21 章へ: Durable Objects の WebSocket（Hibernation）を、この章の `/ws/terms/{slug}` の約束で作る案を渡す。
- 第 13 章へ: CSWSH の攻撃演習はこの章の `Origin` 検査を外した版で作ってよい。第 26 章へ: 同時接続数の負荷試験の題材にしてよい。

## 13. リスクと未決事項

- WebTransport は W3C で CR Snapshot、IETF の HTTP/3 の上の定義は I-D（draft-ietf-webtrans-http3-17）で RFC になっていない。主要ブラウザは対応済み（Baseline 2026）だが、版を書いた解説はすぐ古くなる。鮮度の検査の対象にする。
- `WebSocketStream` は Chrome 124 以降だけで、WHATWG の標準に入っていない。紹介にとどめる。
- Phoenix の L2 が LiveView のフォームで契約（CSRF の 403、`#errors`）を通しにくい場合、L4 の詳細ページだけ LiveView にする折衷になる（第 12 章と相談）。
- WSL2 のネットワークにより、Windows のブラウザから `127.0.0.1` の WebSocket と QUIC（UDP）に届くかが変わる。
- 自作サーバの WebSocket は学習用で、`127.0.0.1` だけで待ち受ける。

ユーザーに聞くこと:

1. L4 の代表を FastAPI（素の WebSocket）と Phoenix（LiveView・Presence）の 2 個にしてよいか。
2. FastAPI の複数プロセスの実演のために Redis を入れるか（入れなければ文書だけにする）。
3. WebTransport と WebRTC のブラウザでの観察（Windows 側）を、ユーザーが行う手順として残してよいか。

## 14. 出典

確認日はすべて 2026-12-09。

- RFC 6455 The WebSocket Protocol（Proposed Standard、2011-12、RFC 7936・8307・8441 が更新）: <https://www.rfc-editor.org/info/rfc6455>
- RFC 7692 Compression Extensions for WebSocket（Proposed Standard、2015-12）: <https://www.rfc-editor.org/rfc/rfc7692.json>
- RFC 8441 Bootstrapping WebSockets with HTTP/2（Proposed Standard、2018-09、RFC 6455 を更新）: <https://www.rfc-editor.org/rfc/rfc8441.json>
- RFC 9220 Bootstrapping WebSockets with HTTP/3（Proposed Standard、2022-06）: <https://www.rfc-editor.org/info/rfc9220>
- WHATWG WebSockets Standard（Last Updated 2026-11-12。`WebSocketStream` は含まない）: <https://websockets.spec.whatwg.org/>
- W3C WebTransport（Candidate Recommendation Snapshot、2026-07-30）: <https://www.w3.org/TR/webtransport/>
- draft-ietf-webtrans-http3-17・draft-ietf-webtrans-http2-16・draft-ietf-webtrans-overview-14（いずれも I-D、2026-11-02）: <https://datatracker.ietf.org/doc/draft-ietf-webtrans-http3/>
- MDN WebTransport（Baseline 2026、2026-03 から）: <https://developer.mozilla.org/en-US/docs/Web/API/WebTransport>。対応の版（Chrome 97、Firefox 114、Safari 26.4）と `WebSocketStream`（Chrome 124 だけ、experimental）は browser-compat-data: <https://github.com/mdn/browser-compat-data/blob/main/api/WebTransport.json>
- Hex: phoenix 1.8.17、phoenix_live_view 1.2.16、phoenix_pubsub 2.4.1、bandit 1.15.0: <https://hex.pm/api/packages/phoenix>（ほかも同じ形の URL）
- PyPI: websockets 17.4（2026-10-30）、fastapi 0.166.0、starlette 1.10.0、uvicorn 0.56.0: <https://pypi.org/pypi/websockets/json>
- npm: socket.io 4.8.4、yjs 13.6.33、y-websocket 3.1.0、ws 8.23.1（`npm view <pkg> version`）: <https://www.npmjs.com/package/socket.io>

【未確認】: Hurl の WebSocket 対応（無い見込み）。HTML Living Standard の server-sent events の節の現状（本文は未取得）。curl の CLI から WebSocket で送信できる範囲。aioquic の例のサーバの WebTransport 対応の範囲。Phoenix の 2 ノードの使用メモリ。RFC 6455 の改訂の動き。
