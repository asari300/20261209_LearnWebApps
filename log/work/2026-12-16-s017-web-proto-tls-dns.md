# S017 `web-proto-tls-dns`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s017-web-proto-tls-dns` |
| worktree | `.git-worktree/s017-web-proto-tls-dns` |
| 章と節 | 第 4 章 4.4 |
| セッション記録 | `log/local/` に手元だけで残る（push しない。2026-12-16 のユーザーの決定） |

## 依頼

`handmade` の TLS 化、DNS の問い合わせを UDP で組む `lab/dns_query.py`、`CONNECT` と absolute-form を通すフォワードプロキシ `lab/proxy.py`、観察の手順 `lab/README.md`、解説 `4-4-tls-dns-proxy.md`、transcripts、用語 5〜8 語、試験。外への通信は、公開のリゾルバ `1.1.1.1` への DNS の問い合わせだけ（`example.com` など、`dig` と `dns_query.py` を合わせて 10 回以内）。ブラウザでの観察はユーザー。

## 決めたこと

- **TLS の設定は環境変数**（`HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY`）。プランの `--tls-cert`・`--tls-key` は、`app.toml` の `start`（`python3 -m handmade`）と、4.3 までの設定の渡し方（環境変数）に合わせて変えた。プランを同じコミットで直した。両方あるときだけ TLS、片方だけは起動しない（黙って平文に落とすと、TLS のつもりで平文を出す）。
- **鍵ログは標準の `SSLKEYLOGFILE`**。TLS のときだけ読み、`SSLContext.keylog_filename` に渡す。契約に無い変数を増やさない。
- **握手は接続のスレッドで行う**（`do_handshake_on_connect=False`）。握手の途中で止まる客が、`accept()` のループを止めないため。失敗は標準エラーに 1 行出して閉じる。
- **TLS 1.2 未満は受けず、ALPN は `http/1.1` だけ**。h2 は話せないので名乗らない（4.5 で扱う）。
- **証明書は `log/local/certs/` に作る**（`.gitignore` 済み）。試験は一時フォルダに作り、`openssl` が無ければ TLS の試験を飛ばす。`-k` は使わず `--cacert`。
- **`dns_query.py` は `--server` を必須にした**（既定のリゾルバを持たない）。送る先を、使う人が毎回書く。EDNS0・TCP への取り直しは無し（TC は表示だけ）。HTTPS レコードは優先度・宛先・`alpn`・`ipv4hint`・`ipv6hint` まで読む（指示は「型の表示まで」。読む方が、`dig` の出力と突き合わせやすい）。
- **`lab/dns_fake.py` を足した**（依頼に無い）。公開のリゾルバでは CNAME と TC が出せず（`www.example.com` に CNAME は無かった）、外への問い合わせの回数も守りたいので、`127.0.0.1` の応答役で CNAME の圧縮ポインタ・TC・NXDOMAIN を観察する。
- **プロキシは別の解析を持つ**（`handmade/http.py` の `read_request` に absolute-form を足さない）。`handmade` は origin server のままで、absolute-form を 400 にする（RFC 9112 の 3.2.2 の MUST に反する不足として、`shortcut:` と解説に書いた）。
- **プロキシの安全**: `127.0.0.1` だけで待ち受け（変更のオプションなし）、許可リストはホスト名の完全一致、**許可の外は接続の前に 403**、同時 16、トンネルは 30 秒で閉じる。要求と応答に `Via`（RFC 9110 の 7.6.3 の MUST）。chunked の要求の本文は 501。
- **外へ出した通信**: DNS の問い合わせ 6 回、すべて `1.1.1.1`（`dns_query.py` で `example.com` の A・AAAA・HTTPS と `www.example.com` の A の 4 回、`dig` で `example.com` の A と HTTPS の 2 回。`dig` は `+tries=1 +retry=0`）。TLS・プロキシ・`curl` は `127.0.0.1` だけ。プロキシ越しに `example.com` を頼む観察は、許可リストで 403 にされ、接続しない。
- **用語を 7 語足した**: `tls-1-3`、`alpn`、`sni`、`dns-https-record`、`dns-resolver`、`forward-proxy`、`http-connect`。URL は WebFetch で開いて確かめた（RFC 9846・7301・6066・9460・9499・9110・9112・1035、MDN ja 2 件）。`seed.json` は `mise run glossary:seed` で 84 → 91 語。

## やったこと

- 足した: `src/Python/wiki-handmade/lab/{dns_query,dns_fake,proxy}.py`・`lab/README.md`、`tests/test_tls_dns_proxy.py`、`content/chapters/04-web-protocols/4-4-tls-dns-proxy.md`、`transcripts/12-tls-handmade.txt`・`13-dns.txt`・`14-proxy.txt`、`content/glossary/` の 7 語、この作業記録。
- 変えた: `handmade/server.py`（`make_tls_context`、`run(…, tls)`）、`handmade/app.py`（`main` の環境変数）、`handmade/http.py`（`shortcut:` のコメントだけ）、`tests/test_steps.py`（標準ライブラリだけの試験が `lab/` も見る）、`src/Python/wiki-handmade/README.md`、`spec/wiki/seed.json`（作り直しだけ）、`mise.toml`（`handmade:test` の説明文）、`CLAUDE.md`（2 章・3 章）、`doc/plan/chapters/04-web-protocols.md`（3・9・10）。
- 変えていない: `spec/wiki/` の文書・試験・スキーマ、契約に関わる動作（TLS の変数が無ければ今まで通り平文）、基準実装、`.claude/`、既存の用語。
- 観察用のサーバ・プロキシ・応答役（ポート 8004・8008・8444・5353）は、起動した PID を指して止め、`ss -ltn` で 0 件を確かめた。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `mise run check` | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run check` | ○ 終了コード 0（`md:lint` 0 件、`handmade:test` 136 件、`wiki-handmade: reached L1 (target L1)`、`wiki:seedtest` 91 語、記録フックの試験 36 件、`portal:check` 通過） |
| `handmade:test` の件数 | 前 111 件（4.1 の 30、4.2 の 50、4.3 の 31）→ 後 136 件（4.4 の 25 件を追加） | ○ |
| 標準ライブラリだけ | `StdlibOnlyTests` が `steps/`・`handmade/`・`lab/`・`tests/` を見る | ○ |
| TLS の起動と 1 往復 | `TlsTests`（TLS 1.3 と ALPN `http/1.1`、TLS 1.2 の客、TLS 1.1 の客の拒否、信頼されない証明書、平文の客、鍵ログ、片方だけの指定） | ○ |
| DNS の組み立てと解読 | `DnsBuildTests`・`DnsParseTests`（固定のバイト列、圧縮、A・AAAA・CNAME・HTTPS、TC、NXDOMAIN、壊れたメッセージ、ポインタの輪、127.0.0.1 の UDP の応答役） | ○ |
| プロキシの許可と拒否 | `ProxyTests`（許可リストの完全一致、absolute-form の書き換えと `Via`、外は 403、400・501・502、`CONNECT` で TLS を通す） | ○ |
| 用語の数 | 84 → 91 語。ポータルのビルドで検査、リンク切れ 0 件（`portal:check`） | ○ |
| transcripts に道具の版と日付 | `12`〜`14` の先頭 | ○ |
| ステージした差分の漏洩検査 | `finish-session` の 3 | 下の結果の行 |
| 外への通信 | DNS 6 回（上限 10）、宛先は `1.1.1.1` だけ | ○ |
| ブラウザでの観察 | 解説の 6 章 | 【未確認: ブラウザでの観察はユーザーが行う】 |

- ステージした差分の漏洩検査: 0 件（`finish-session` の 3 の検索。コミットの前に実行）

## 残したこと

- **ブラウザでの観察: 未着手（ユーザーが行う）**。解説の 6 章（`https://localhost:8444/` の警告、Protocol 列、`__Host-` の Cookie が `https://127.0.0.1` で保存されるか）。
- **Wireshark での鍵ログの復号: 未着手（ユーザーが行う）**。
- **Anki のカード: 未着手**。`topics` に使える slug: `tls-1-3`、`alpn`、`sni`、`dns`、`dns-https-record`、`dns-resolver`、`forward-proxy`、`http-connect`、`tls`。
- **`shortcut:` で残した所**: 解説の 5 章の表。主なもの: origin server が absolute-form を受けない、`dns_query` は EDNS0・TCP・SOA/MX/TXT の中身が無い、プロキシは 1 往復だけで認証なし。
- **確かめていないこと**: 再帰リゾルバのたどり方の実出力（`dig +trace`・`+norecurse` は回数を守るため行っていない）、`X25519MLKEM768` の仕様、RFC 9846 の本文の全部、RFC 6125・9525、ALPN を `h2` にしたときの実際の挙動（解説の小演習 3）、NSS の鍵ログ形式の文書。
- **この環境の挙動**: 閉じたローカルのポートへの接続が、拒否ではなく 5 秒の待ちで失敗する（プロキシの 502 の記録が `timed out`）。試験は 502 を待つので、その試験だけ 5 秒かかる。
- **4.5（HTTP/2・3）への引き継ぎ**:
  1. `server.make_tls_context` の ALPN を `["h2", "http/1.1"]` にすれば、h2 を選ばせる入口になる。ただし `handmade` は h2 を話せない。`proto-lab-h2h3/`（Hypercorn）は別の実装で、TLS の証明書は同じ `log/local/certs/` のものを使える（`-addext subjectAltName` 付きの自己署名。コミットしない）。
  2. `transcripts/12` の ALPN の観察（`ALPN: server accepted http/1.1`、`using HTTP/1.x`）と、同じ `curl` で h2 が選ばれる形を並べると比較になる。`curl` は HTTP/3 に対応していない（`HTTP3` が Features に無い）。
  3. HTTPS レコードの `alpn=h3,h2`（`transcripts/13` の 2）は、`Alt-Svc`（4.5）の「接続の前に知る」側の対。`dns_query.py` で読める。
  4. 外への通信は、4.5 でも DNS の問い合わせだけ（10 回以内）。この節で 6 回使ったので、4.5 は別に数える。`openssl s_client -quic` を公開ホストに当てる案（プランの 9 の (b)）は、この範囲では行えない。
  5. TLS 1.3 の鍵ログの形式と手順は、`lab/README.md` の 2 章にある。
- Hurl の実行には、この機械では `LD_LIBRARY_PATH` の一時の回避が要る（`libxml2.so.2` が無い）。
