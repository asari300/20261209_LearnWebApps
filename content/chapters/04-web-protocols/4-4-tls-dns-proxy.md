# 4.4 TLS・DNS・プロキシ（下書き）

状態: 下書き（S017、2026-12-16）。カードは、記法が決まってから足す。**ブラウザでの観察は、まだ誰も行っていない**（6 章。結果の欄は【未確認】）。

## この節で学ぶこと

- 自作サーバ `handmade` を TLS で包み、**TLS 1.3 のハンドシェイク**を `openssl s_client` と `curl -v` で読む。ClientHello の SNI と ALPN、サーバが返す ALPN、証明書の確認、鍵ログ（`SSLKEYLOGFILE`）。
- **DNS の問い合わせを UDP で自分で組み立て**、応答のバイト列を読む。名前の圧縮ポインタ、`TC` ビット、A・AAAA・CNAME・HTTPS（型 65）。`dig` の出力と突き合わせる。
- **フォワードプロキシ**を書き、`absolute-form` の要求と `CONNECT` の違いを見る。`CONNECT` のあとの TLS は、プロキシが暗号文を写すだけで、中身を見ない。
- 範囲外: 証明書の運用（ACME、更新）とリバースプロキシは第 18 章。攻撃の事例（TLS の剥がし、プロキシの悪用）は第 13 章。HTTP/2・HTTP/3 は 4.5。

コードは [src/Python/wiki-handmade/](../../../src/Python/wiki-handmade/)（`handmade/server.py` の TLS、`lab/dns_query.py`・`lab/dns_fake.py`・`lab/proxy.py`）。依存は標準ライブラリだけ。観察の手順は [lab/README.md](../../../src/Python/wiki-handmade/lab/README.md)。

## 用意するもの（確認日 2026-12-16、手元）

| 道具 | 版 | 使い方 |
| --- | --- | --- |
| Python | 3.14.7（`python3`。`ssl` は OpenSSL 3.6.4 に結合）。試験は uv の 3.15.2（OpenSSL 3.5.9） | サーバ、`lab/` の道具 |
| `openssl`（CLI） | 4.1.0（2026-10-23） | 証明書の作成、`s_client` |
| curl | 8.18.0（OpenSSL 3.5.5、nghttp2 1.68.0） | `-v`、`--cacert`、`-x`（プロキシ） |
| dig | 9.20.24 | DNS の観察 |
| ブラウザ | 【未確認: ブラウザでの観察はユーザーが行う。版は観察した人が書く】 | 6 章 |

契約の起動の約束（`PORT`・`HOST`・`WIKI_DB`・`WIKI_SEED`）は変えていない。TLS の設定は、契約に無い環境変数で渡す。

| 変数 | 意味 |
| --- | --- |
| `HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY` | 証明書と秘密鍵（PEM）のパス。**両方あるときだけ TLS**。片方だけなら起動しない。どちらも無ければ、今まで通り平文（契約テストの L1） |
| `SSLKEYLOGFILE` | TLS のときだけ読む。あれば、そこへ鍵ログ（NSS 形式）を書く。鍵の秘密が出るので、観察のときだけ使う |

観察の出力は `transcripts/12-tls-handmade.txt`・`13-dns.txt`・`14-proxy.txt`（各ファイルの先頭に道具の版と日付）。

### 外へ出した通信

ユーザーが決めた範囲（`doc/plan/README.md` の 7.8）に従った。**外へ出したのは、公開のリゾルバ `1.1.1.1` への DNS の問い合わせ（UDP 53）だけ。全部で 6 回**（`lab/dns_query.py` が 4 回、`dig` が 2 回。上限は 10 回。名前は `example.com` と `www.example.com`）。TLS・プロキシ・`curl` は、すべて `127.0.0.1`（`localhost`）。プロキシに `example.com` を頼む観察（`14-proxy.txt` の 4 章）は、許可リストで 403 にされ、接続を試みないので、外へは何も出ない。自動試験は外へ出ない。

## 1. handmade を TLS で包む

`server.make_tls_context(certfile, keyfile, keylog)` が `ssl.SSLContext(PROTOCOL_TLS_SERVER)` を作る。

- **TLS 1.2 未満は受けない**（`minimum_version = TLSv1_2`）。1.3 が使える客なら 1.3 になる。
- **ALPN は `http/1.1` だけ**（`set_alpn_protocols`）。このサーバは h2 を話せないので、名乗らない（4.5 で h2 を扱う）。客が `h2` だけを提案すると、サーバは何も選ばず、握手は通る（`transcripts/12` の 6）。ALPN が決まらなくても接続は切れない。使うプロトコルを客が決める。
- 握手は、**接続を受けたスレッドで** `do_handshake()` する。握手の途中で止まる客が、受け付けのループを止めないため（受け付けの `accept()` は 1 本のスレッドで回る）。失敗は `tls handshake failed: …` を標準エラーに出して閉じる。平文の客が来ると `HTTP_REQUEST`（`transcripts/12` の 12）。
- 握手のあとの `SSLSocket` は、`recv`・`sendall` が使えるので、**4.1〜4.3 の部品はそのまま動く**（`Reader`、`send_response`）。TLS を知っているのは `server.run` と起動だけ。

### 証明書（自己署名。コミットしない）

```bash
mkdir -p log/local/certs   # log/local/ は .gitignore 済み
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
  -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 \
  -keyout log/local/certs/key.pem -out log/local/certs/cert.pem
```

- **秘密鍵と証明書は、リポジトリに入れない。** 試験は一時フォルダに作り（`openssl` が無ければ飛ばす）、観察は `log/local/certs/`。
- `subjectAltName` が要る。現代の客は、ホスト名の照合に CN を使わず SAN だけを見る（`curl` の出力: `subjectAltName: "localhost" matches cert's "localhost"`）。**【未確認: RFC 6125・9525 の本文は読んでいない】**。IP で繋ぐ試験があるので `IP:127.0.0.1` も入れた。
- 自己署名は、発行者と持ち主が同じ（`issuer: CN=localhost`）。誰も保証しないので、システムの信頼の一覧には無く、そのままでは `curl: (60) … self-signed certificate`（`transcripts/12` の 10）。観察では `--cacert cert.pem` で「この証明書だけを信頼する」。**`-k`（検証をやめる）は使わない。** 本物の証明書（ACME など）は第 18 章。

### 起動

```bash
cd src/Python/wiki-handmade
PORT=8444 WIKI_DB=/tmp/wiki-tls.db WIKI_SEED=../../../spec/wiki/seed.json \
  HANDMADE_TLS_CERT=../../../log/local/certs/cert.pem HANDMADE_TLS_KEY=../../../log/local/certs/key.pem \
  python3 -m handmade
curl -v --cacert ../../../log/local/certs/cert.pem https://localhost:8444/healthz
```

## 2. TLS 1.3 のハンドシェイクを読む

`transcripts/12-tls-handmade.txt`（`openssl s_client`・`curl -v`）。

```text
客                                                    サーバ
ClientHello  supported_versions, key_share,
             server_name (SNI), ALPN            ──→
                                                ←──  ServerHello  key_share
                                                     ── ここから暗号化 ──
                                                ←──  EncryptedExtensions（ALPN の返事）
                                                ←──  Certificate、CertificateVerify、Finished
Finished                                        ──→
アプリのデータ（GET /healthz …）                  ⇄    （応答のあと NewSessionTicket）
```

- `curl -v` の行（`transcripts/12` の 8）が、この順で出る: `Client hello (1)`、`Server hello (2)`、`Encrypted Extensions (8)`、`Certificate (11)`、`CERT verify (15)`、`Finished (20)`、そして応答のあとの `Newsession Ticket (4)`。`openssl s_client -trace`（`transcripts/12` の 3）は、`ClientHello` の拡張に `server_name`（長さ 14）と `application_layer_protocol_negotiation`（長さ 11）が見え、サーバの ALPN の返事は **ServerHello の後ろの ApplicationData（暗号化された記録）の中**にあることを見せる。**平文で読めるのは、ClientHello と ServerHello までで、証明書もサーバの ALPN の返事も暗号化されている**（TLS 1.2 では証明書が平文だった）。この「暗号化の始まる位置」の説明は、手元の出力からの読みで、**【未確認: RFC 9846 の本文の該当節は、全部は読んでいない（概要の図と、要点の拡張の記述まで）】**。
- **ClientHello の `supported_versions`** が、本当の版の交渉の場所（`legacy_version` は古い装置のための見せかけ。RFC 9846 の 5 章に、記録層の `legacy_record_version` は「無視しなければならない」とある）。**`key_share`** に、客が先に鍵交換の材料を載せるので、鍵が 1 往復で決まる。手元の出力の群は `X25519MLKEM768`（`s_client` と `curl` の両方に出る名前。古典の X25519 と ML-KEM の組と読めるが、**【未確認: 仕様は読んでいない】**）。サイズが `ClientHello` 1578 バイトと大きいのは、この `key_share`（1258 バイト）のため。
- **SNI**（[SNI](../../glossary/sni.md)、RFC 6066 の 3 章）: 客が接続したい**ホスト名**を、握手の最初（平文）で伝える拡張。1 つの IP アドレスで複数のサイトを出し分けるため（バーチャルホスト）。IP アドレスそのものは入れない。`handmade` は、**SNI を見ずに 1 枚の証明書を返す**。SNI を `other.invalid` にしても握手は通り（`transcripts/12` の 7）、**照合の失敗を決めるのは客**（`-verify_hostname` を付けると `hostname mismatch`）。つまり SNI は「どの証明書を出すか」の道具で、サーバが選ばなければ飾りになる。
- **ALPN**（[ALPN](../../glossary/alpn.md)、RFC 7301）: 同じポートで複数のアプリのプロトコルが動くとき、握手の中で合意する。客は `h2,http/1.1` を提案し、サーバが 1 つ選ぶ（`curl -v`: `ALPN: curl offers h2,http/1.1` → `ALPN: server accepted http/1.1` → `using HTTP/1.x`）。**握手に載せるので、追加の往復が要らない。** 4.5 で、これを `h2` が選ばれる形にする。
- **TLS 1.2 の客**は通る（`-tls1_2`。`Protocol version: TLSv1.2`、`ECDHE-ECDSA-AES256-GCM-SHA384`）。**TLS 1.1 の客は断られる**: `openssl s_client` の既定は 1.1 を話さない（`no protocols available`）ので、`-cipher 'ALL:@SECLEVEL=0'` で客の制限を外すと、サーバが `protocol version`（警告 70）で切る（`transcripts/12` の 5）。サーバの標準エラーには `UNSUPPORTED_PROTOCOL`。
- 応答の `ETag`・`Content-Length` は、平文のときと同じ（TLS は HTTP の外側の層）。`Secure` 属性つきの Cookie を、`https://` で観察できる（6 章）。

### 鍵ログ（`SSLKEYLOGFILE`）

TLS 1.3 は、握手のあとの通信を暗号化し、使う鍵を**通信の外に出さない**。観察のために、鍵を**ファイルに書き出す**取り決めが、事実上の標準としてある（NSS の鍵ログ形式。ブラウザ、`curl`、OpenSSL ベースの道具が `SSLKEYLOGFILE` を読む）。`transcripts/12` の 11: `curl` が書いた行のラベルは、`CLIENT_HANDSHAKE_TRAFFIC_SECRET`・`SERVER_HANDSHAKE_TRAFFIC_SECRET`・`CLIENT_TRAFFIC_SECRET_0`・`SERVER_TRAFFIC_SECRET_0`・`EXPORTER_SECRET`。各行は「ラベル、ClientHello の乱数（16 進）、秘密（16 進）」。`handmade` も同じ形式で書く（Python の `SSLContext.keylog_filename`）。

- **この値は秘密。** これがあれば、その接続のパケットを復号できる。エージェントは、鍵ログを `log/local/`（コミットしない）に置き、**値は文書にも転記に載せない**（`transcripts` は `<secret>`）。
- 復号して中身を見る（Wireshark に鍵ログを渡す）のは、**ユーザーが行う**（`tcpdump` の導入と Windows 側の Wireshark が要る）。エージェントは、鍵ログの生成までを用意する。**【未確認: Wireshark での復号は行っていない】**。
- 鍵ログの出典: RFC 9846 は、この形式を定めていない（読んだ範囲に `SSLKEYLOGFILE` も鍵ログの記述も無い）。NSS の形式の文書は**【未確認: 開いていない】**。出力（ラベルと形）は手元の実行から。

## 3. DNS の問い合わせを UDP で組み立てる

`lab/dns_query.py`（標準ライブラリだけ）。問い合わせの組み立て `build_query` と、応答の読み取り `parse_message` は**バイト列だけを見る純関数**。ネットワークに出るのは `query()` だけ。形式は RFC 1035 の 4 章。

```text
ヘッダ 12 バイト: ID(2) | フラグ(2) | QDCOUNT(2) ANCOUNT(2) NSCOUNT(2) ARCOUNT(2)
フラグ: QR(1) Opcode(4) AA(1) TC(1) RD(1) RA(1) Z(3) RCODE(4)
質問:   名前 | 型(2) | クラス(2)        名前 = 長さ 1 バイト + ラベル の並び、最後は 00
答え:   名前 | 型(2) | クラス(2) | TTL(4) | RDLENGTH(2) | RDATA
```

`transcripts/13` の 1: `example.com` の A を送ると、**29 バイト**（`ca d6 01 00 00 01 …`: ID、フラグ `0100` = RD だけ、質問 1 つ）。返ってきた **61 バイト**は、フラグ `8180`（QR・RD・RA）、答え 2 件。答えの名前は **`c0 0c`**。

- **名前の圧縮**（RFC 1035 の 4.1.4）: 長さの上位 2 ビットが `11` なら、残りの 14 ビットが「メッセージの先頭からのずれ」。`c0 0c` は「12 バイト目」= 質問の `example.com`。名前を繰り返さないための仕組み。**ポインタは、ほかのポインタを指せる**ので、自分を指す輪を作れる（読み取りが終わらない）。`read_name` は、たどる回数を 32 に絞り、メッセージの外を指すポインタを拒む（試験: 輪、途中で切れた名前）。`transcripts/13` の 5（`lab/dns_fake.py`）は、CNAME の中身（`edge` + `c0 10`）と、次の答えの名前（`c0 2d` = CNAME の中身そのもの）を、ポインタ越しに読む例。
- **UDP と TC**: UDP のメッセージは 512 バイトまで（RFC 1035 の 4.2.1）で、超えると切り詰められて **TC ビット**が立つ。**EDNS0 の OPT** を付ければ大きくできる（`dig` は既定で付ける。`udp: 1232`）が、`dns_query.py` は付けない。TC が立ったら TCP で取り直すのが決まり（このツールは**取り直さず**、表示だけ: `transcripts/13` の `big.example.com`）。
- **型**: A（1）、NS（2）、CNAME（5）、SOA（6）、MX（15）、TXT（16）、AAAA（28）、OPT（41）、**HTTPS（65）**。A・AAAA・CNAME・NS は中身を読み、**HTTPS は優先度・宛先・`alpn`・`ipv4hint`・`ipv6hint` まで読む**（それ以外の鍵は 16 進）。SOA・MX・TXT は 16 進のまま。
- **HTTPS レコード**（[HTTPS レコード](../../glossary/dns-https-record.md)、RFC 9460）: `1 . alpn=h3,h2 ipv4hint=… ipv6hint=…`（`transcripts/13` の 2）。先頭の `1` は SvcPriority（0 は別名の指示、それ以外は「この宛先の接続の情報」）、`.` は TargetName（「この名前自身」）、`alpn=h3,h2` は「この宛先は HTTP/3 と HTTP/2 を話す」。**接続する前に**、客が「最初から h3 で行ける」と知れる。`Alt-Svc`（4.5）が、一度つないだあとで知らせるのと対になる。

### 再帰とリゾルバ

`dns_query.py` は **スタブリゾルバ**（自分では引き切らない）として、`1.1.1.1`（**再帰リゾルバ**。[リゾルバ](../../glossary/dns-resolver.md)）に **RD（再帰を望む）= 1** で聞く。再帰リゾルバが、ルート → TLD → 権威サーバと順にたどって答えを集め、**RA（再帰が使える）= 1** で返す（手元の応答のフラグ `8180`）。`dig @1.1.1.1 … +norecurse` は、たどらずにキャッシュだけを聞く形だが、**今回は外への回数を絞るため行っていない**。ルートからたどる `dig +trace` も、外へ多数の問い合わせを出すので行っていない（**【未確認: 再帰のたどり方の実際の出力は取っていない】**）。

`dig` の出力との突き合わせ（`transcripts/13` の 3）: 同じ `example.com` の A に、`dig` は `ad`（検証済み）フラグと `OPT PSEUDOSECTION`（EDNS0）を付けて表示する。ほかに、TTL と順序は取得のたびに変わる。`dig` の HTTPS の表示は `alpn="h3,h2"`（引用符つき）で、`dns_query.py` は `alpn=h3,h2`。

**`www.example.com` は CNAME を持たなかった**（A が直接返った）。CNAME の解読は、`lab/dns_fake.py`（`127.0.0.1` の応答役）と、固定のバイト列の単体試験で確かめた。

## 4. フォワードプロキシ `lab/proxy.py`

[フォワードプロキシ](../../glossary/forward-proxy.md)は、**客が選んで**使う仲介役（RFC 9110 の 3.7）。客は要求の対象を 2 通りで書く。

| 要求 | 対象の形 | プロキシがすること |
| --- | --- | --- |
| `GET http://127.0.0.1:8004/healthz HTTP/1.1` | **absolute-form**（RFC 9112 の 3.2.2） | 宛先に繋ぎ、対象を origin-form（`/healthz`）に直して送り、応答を返す |
| `CONNECT localhost:8444 HTTP/1.1` | **authority-form**（同 3.2.3）。`host:port` だけ | 宛先に繋ぎ、`200 Connection Established` を返し、**以後はバイト列を写すだけ** |

- **absolute-form は、プロキシに話すときの形**。プロキシが宛先を知るには、対象に宛先が要る。`curl -x` の出力（`transcripts/14` の 1）: `> GET http://127.0.0.1:8004/healthz HTTP/1.1`、`> Proxy-Connection: Keep-Alive`。**origin server は absolute-form も受けなければならない**（RFC 9112 の 3.2.2: "A server MUST accept the absolute-form in requests"）が、`handmade` は受けず 400 にする（`transcripts/14` の 2）。これは **この実装の既知の不足**（`http.py` の `shortcut:`）。
- **`CONNECT` と TLS**（[CONNECT メソッド](../../glossary/http-connect.md)、RFC 9110 の 9.3.6）: `https://` の宛先は、プロキシが HTTP を読めないので、`CONNECT` で**トンネル**を開けてもらい、その中で客が宛先と TLS を張る。`transcripts/14` の 3: `CONNECT localhost:8444` → `200 Connection Established` → その上で `ALPN: server accepted http/1.1`、`SSL certificate verified`。**証明書の検証は、客と宛先の間で行われる**。プロキシは暗号文を写すだけで、中身も証明書も見ない（見られない）。2xx のあと、プロキシは「トンネルモード」に入る（RFC 9110 の 9.3.6）。
- **`Via`**: RFC 9110 の 7.6.3 は、プロキシは転送する各メッセージに適切な `Via` を付けなければならない（"A proxy MUST send an appropriate Via header field … in each message that it forwards"）と言う。`proxy.py` は、要求と応答に `Via: 1.1 lab-proxy` を付ける（`transcripts/14` の 1）。**ホップごとのヘッダ**（`Connection`・`Proxy-Connection`・`Keep-Alive`・`Proxy-Authorization`）は、次へ渡さず、`Connection: close` に付け替える。

### オープンプロキシにしない

`CONNECT` を何にでも通すプロキシは、迷惑メールの中継や攻撃の踏み台にされる（MDN の CONNECT のページも、許す宛先とポートを絞るよう書く）。`proxy.py` は:

1. **`127.0.0.1` だけで待ち受ける**。変えるオプションが無い。
2. **中継先は許可リスト**（既定 `127.0.0.1`・`localhost`）。ホスト名の**完全一致**だけ（`evil.localhost` や `localhost.example.com` は通さない）。
3. **許可リストの外は、接続を試みる前に 403**（`transcripts/14` の 4: `example.com` を頼んでも、外へ何も出ない）。`--allow` で足せるが、足したホストへの通信は自分の責任。
4. 同時接続は 16 まで。トンネルは 30 秒来なければ閉じる。

## 5. 手を抜いた所（`shortcut:`）

| 場所 | 足りないこと | 直すとき |
| --- | --- | --- |
| `http.read_request` | origin server として absolute-form を受けない（RFC 9112 の 3.2.2 の MUST に反する） | 本番で使うときは必須。プロキシの背後に置くなら受ける |
| `server.run` | 握手の失敗の記録は 1 行。TLS の `close_notify` を送らずに閉じる（`Connection: close` の応答のあと）。クライアント証明書（mTLS）、OCSP、証明書の再読み込みは無い | 運用は第 18 章 |
| `server.make_tls_context` | 暗号スイートは OpenSSL の既定。`SSLContext` の選び方の評価（Mozilla の推奨設定など）はしていない | 本番の設定のとき |
| `dns_query` | TCP への取り直し、EDNS0、SOA・MX・TXT の中身、`ad` などのフラグの表示、DNSSEC、再送が無い | DNS を道具にするとき |
| `dns_query` | `--server` を必須にした（既定のリゾルバを持たない）。送る先の確認は、使う人が行う | — |
| `proxy` | `Connection: close` の 1 往復だけ（持続接続なし）。chunked の**要求**の本文は 501。認証なし。ログは標準エラー。IPv6 の中継先は `[::1]` の書式だけ受ける | プロキシを道具にするとき |
| `proxy` | `localhost` の名前解決を OS に任せる（`localhost` が `127.0.0.1` 以外を指す設定だと、許可リストの意図を外れる） | 許可を IP アドレスで持つ |

## 6. ブラウザでの観察（ユーザーが行う）

**エージェントはブラウザを使わない。** 結果の欄は、観察した人が埋める。「予測」は、仕様と実装から導いた予想で、観察の結果ではない。

```bash
cd src/Python/wiki-handmade
SEED=../../../spec/wiki/seed.json; C=../../../log/local/certs
PORT=8444 WIKI_DB=/tmp/wiki-tls.db WIKI_SEED=$SEED HANDMADE_TLS_CERT=$C/cert.pem HANDMADE_TLS_KEY=$C/key.pem python3 -m handmade
```

Windows のブラウザから WSL の `127.0.0.1:8444` に届くかは、WSL2 のネットワーク（NAT かミラー）による【未確認】。届かなければ、ここで止めて報告する。

| 手順 | 開く URL | 見る場所 | 予測 | 結果 |
| --- | --- | --- | --- | --- |
| a | `https://localhost:8444/healthz` | アドレスバー | 「保護されていない通信 / 証明書が信頼されない」の警告が出る（自己署名。`--cacert` を付けない `curl` と同じ理由） | 【未確認: ブラウザでの観察はユーザーが行う】 |
| b | a で警告を越えたあと、開発者ツールの Network の Protocol 列 | `http/1.1` | `http/1.1`（このサーバは h2 を名乗らない） | 【未確認: ブラウザでの観察はユーザーが行う】 |
| c | 開発者ツールの Security（または証明書の表示） | 版・暗号スイート・証明書の持ち主 | TLS 1.3、`CN=localhost` | 【未確認: ブラウザでの観察はユーザーが行う】 |
| d | `https://127.0.0.1:8444/lab/cookie?value=hello&prefix=host&secure=1&path=/` | Cookies | `__Host-lab` が**保存される**（`https`、`Secure`、`Path=/`、`Domain` なし）。4.3 で `http://127.0.0.1` では不明だった行 | 【未確認: ブラウザでの観察はユーザーが行う】 |
| e | `http://127.0.0.1:8444/healthz`（`http` で TLS のポートへ） | 画面 | 接続が切れる（サーバの標準エラーに `HTTP_REQUEST`） | 【未確認: ブラウザでの観察はユーザーが行う】 |

観察のあと、ターミナルは `Ctrl-C` で止める。

## 小演習

1. **DNS のバイト列を読む。** `transcripts/13` の 1 の「受けた 61 バイト」を、手でヘッダ・質問・答えに分け、答えの名前 `c0 0c` が指す場所と、`00 04` が何かを説明する（答え: 12 バイト目の質問の名前。RDLENGTH = 4 = IPv4 アドレスの長さ）。
2. **許可リストを破る試み。** `proxy.py` を起こし、`CONNECT evil.localhost:8444`、`GET http://localhost.example.com/`、`CONNECT 127.0.0.2:8444` を送る。どれが 403 か（答え: すべて 403。完全一致だけ通す。`127.0.0.2` も loopback だが、許可リストの文字列に無い）。
3. **ALPN を変える。** `handmade/server.py` の `set_alpn_protocols(["http/1.1"])` を `["h2", "http/1.1"]` に直して `curl --http2` を当てると、何が起きるか（予測: curl が `h2` を選び、サーバは HTTP/2 の前置き `PRI * HTTP/2.0` を HTTP/1.1 として読んで 400 か 505。**これは 4.5 の小演習につなげる。実行して確かめるまで【未確認】**）。作業用の写しで行い、元に戻す。

## 試験

```bash
mise run handmade:test                        # 4.1〜4.4 の全部。標準の unittest だけ。外へ出ない
mise run wiki:test src/Python/wiki-handmade   # reached L1 (target L1)。TLS の設定が無ければ、平文のまま
```

`tests/test_tls_dns_proxy.py`: DNS（問い合わせのバイト列、名前の圧縮、A・AAAA・CNAME・HTTPS、TC、NXDOMAIN、壊れたメッセージ、ポインタの輪、`127.0.0.1` の UDP の応答役との 1 往復と、ID が違う偽の応答の無視）。TLS（TLS 1.3 と ALPN と 1 往復、TLS 1.2 の客、TLS 1.1 の客の拒否、信頼されない証明書、平文の客、鍵ログ、片方だけの指定）。プロキシ（absolute-form の書き換えと `Via`、許可リストの外の 403、400・501・502、`CONNECT` で TLS を通す）。TLS の試験は、証明書をその場で作る（`openssl` が無ければ飛ばす）。

## 出典

確認日はすべて 2026-12-16（URL を開いて確かめた範囲。長いページは、先頭からの一部だけを読んだものがある）。

- RFC 9846 TLS 1.3（Standards Track、2026-07、RFC 8446 を廃止）: <https://www.rfc-editor.org/rfc/rfc9846.html>（2 Protocol Overview の要点と、拡張の記述。本文の全部は読んでいない）
- RFC 7301 ALPN（Standards Track、2014-07）: <https://www.rfc-editor.org/rfc/rfc7301.html>
- RFC 6066 TLS Extensions（2011-01）3 Server Name Indication: <https://www.rfc-editor.org/rfc/rfc6066.html#section-3>（後続の RFC による更新の有無は、ページからは確かめられなかった【未確認】）
- RFC 1035 Domain Names - Implementation and Specification（1987-11）4.1.1 Header、4.1.4 Message compression、4.2.1 UDP usage（512 バイト）: <https://www.rfc-editor.org/rfc/rfc1035.html>
- RFC 9460 SVCB と HTTPS レコード（Standards Track、2023-11）: <https://www.rfc-editor.org/rfc/rfc9460.html>
- RFC 9499 DNS Terminology（BCP 219、2024-03）6 DNS Servers and Clients: <https://www.rfc-editor.org/rfc/rfc9499.html>
- RFC 9110 HTTP Semantics 3.7 Intermediaries、7.6.3 Via、9.3.6 CONNECT: <https://www.rfc-editor.org/rfc/rfc9110.html>
- RFC 9112 HTTP/1.1 3.2.2 absolute-form、3.2.3 authority-form: <https://www.rfc-editor.org/rfc/rfc9112.html>
- MDN（日本語）: プロキシーサーバーとトンネリング <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Proxy_servers_and_tunneling>、CONNECT <https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Methods/CONNECT>

【未確認】

- **ブラウザでの観察の全部**（6 章の表）。Windows のブラウザから WSL の `127.0.0.1` に届くか。
- Wireshark での鍵ログによる復号（ユーザーが行う）。NSS の鍵ログ形式の文書。
- 再帰リゾルバのたどり方の実出力（`dig +trace`・`+norecurse` は、外への通信の回数を守るため行っていない）。
- `X25519MLKEM768` の仕様。RFC 9846 の本文の全部（暗号化の始まる位置の記述の該当節、`supported_versions` の節）。
- RFC 6125・9525（証明書のホスト名の照合の規則）。
- ALPN を `h2` に直したときの実際の挙動（小演習 3。4.5 で確かめる）。

## English summary

Section 4.4 wraps the hand-made server in TLS with the standard `ssl` module when `HANDMADE_TLS_CERT` and `HANDMADE_TLS_KEY` are both set (TLS 1.2 or later, ALPN `http/1.1` only, optional key log through `SSLKEYLOGFILE`; plain HTTP stays the default so the contract tests are unchanged), observes the TLS 1.3 handshake with `openssl s_client` and `curl -v`, builds and parses DNS messages over UDP by hand (`lab/dns_query.py`: name compression, the TC bit, A/AAAA/CNAME/HTTPS), and adds a forward proxy (`lab/proxy.py`) that forwards absolute-form requests and `CONNECT` tunnels, but only to an allow-list (default: `127.0.0.1` and `localhost`; everything else gets 403 before any connection is attempted). The only traffic that left the machine was 6 DNS queries to the public resolver 1.1.1.1 for `example.com` and `www.example.com`. Certificates are self-signed and generated under `log/local/` (never committed). Browser observations are listed with predictions and marked unconfirmed.
