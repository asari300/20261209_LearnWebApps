---
chapter: 4
section: 4
name: TLS・DNS・プロキシ
state: wip
apps: [wiki-handmade]
terms: [tls-1-3, alpn, sni, dns-https-record, dns-resolver, forward-proxy, http-connect]
---

# 4.4 TLS・DNS・プロキシ（下書き）

状態: 下書き（S017、2026-12-16。S018 が 2026-12-17 に、RFC の原文で確かめられる【未確認】を確かめ直した。記録は `doc/research/web-proto-source-check-2026-12-17.md`）。カードは `content/cards/04-web-protocols/` にある（第 4 章で 60 枚）。**ブラウザーでの観察は、まだ誰も行っていない**（6 章。結果の欄は【未確認】）。

## この節で学ぶこと

- 自作サーバー `handmade` を TLS で包み、**TLS 1.3 のハンドシェイク**を `openssl s_client` と `curl -v` で読む。ClientHello の SNI と ALPN、サーバーが返す ALPN、証明書の確認、鍵ログ（`SSLKEYLOGFILE`）。
- **DNS の問い合わせを UDP で自分で組み立て**、応答のバイト列を読む。名前の圧縮ポインタ、`TC` ビット、A・AAAA・CNAME・HTTPS（型 65）。`dig` の出力と突き合わせる。
- **フォワードプロキシ**を書き、`absolute-form` の要求と `CONNECT` の違いを見る。`CONNECT` のあとの TLS は、プロキシが暗号文を写すだけで、中身を見ない。
- 範囲外: 証明書の運用（ACME、更新）とリバースプロキシは第 18 章。攻撃の事例（TLS の剥がし、プロキシの悪用）は第 13 章。HTTP/2・HTTP/3 は 4.5。

コードは [src/Python/wiki-handmade/](../../../src/Python/wiki-handmade/)（`handmade/server.py` の TLS、`lab/dns_query.py`・`lab/dns_fake.py`・`lab/proxy.py`）。依存は標準ライブラリだけ。観察の手順は [lab/README.md](../../../src/Python/wiki-handmade/lab/README.md)。

## 用意するもの（確認日 2026-12-16、手元）

| 道具 | 版 | 使い方 |
| --- | --- | --- |
| Python | 3.14.7（`python3`。`ssl` は OpenSSL 3.6.4 に結合）。試験は uv の 3.15.2（OpenSSL 3.5.9） | サーバー、`lab/` の道具 |
| `openssl`（CLI） | 4.1.0（2026-10-23） | 証明書の作成、`s_client` |
| curl | 8.18.0（OpenSSL 3.5.5、nghttp2 1.68.0） | `-v`、`--cacert`、`-x`（プロキシ） |
| dig | 9.20.24 | DNS の観察 |
| ブラウザー | 【未確認: ブラウザーでの観察はユーザーが行う。版は観察した人が書く】 | 6 章 |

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

- **TLS 1.2 未満は受けない**（`minimum_version = TLSv1_2`）。1.3 が使えるクライアントなら 1.3 になる。
- **ALPN は `http/1.1` だけ**（`set_alpn_protocols`）。このサーバーは h2 を話せないので、名乗らない（4.5 で h2 を扱う）。クライアントが `h2` だけを提案すると、サーバーは何も選ばず、握手は通る（`transcripts/12` の 6）。ALPN が決まらなくても接続は切れない。使うプロトコルをクライアントが決める。
- 握手は、**接続を受けたスレッドで** `do_handshake()` する。握手の途中で止まるクライアントが、受け付けのループを止めないため（受け付けの `accept()` は 1 本のスレッドで回る）。失敗は `tls handshake failed: …` を標準エラーに出して閉じる。平文のクライアントが来ると `HTTP_REQUEST`（`transcripts/12` の 12）。
- 握手のあとの `SSLSocket` は、`recv`・`sendall` が使えるので、**4.1〜4.3 の部品はそのまま動く**（`Reader`、`send_response`）。TLS を知っているのは `server.run` と起動だけ。

### 証明書（自己署名。コミットしない）

```bash
mkdir -p log/local/certs   # log/local/ は .gitignore 済み
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
  -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 \
  -keyout log/local/certs/key.pem -out log/local/certs/cert.pem
```

- **秘密鍵と証明書は、リポジトリに入れない。** 試験は一時フォルダに作り（`openssl` が無ければ飛ばす）、観察は `log/local/certs/`。
- `subjectAltName` が要る。現代のクライアントは、ホスト名の照合に CN を使わず SAN だけを見る（`curl` の出力: `subjectAltName: "localhost" matches cert's "localhost"`）。RFC 9525（2023-11。RFC 6125 を廃止）の 2 章は「Common Name の RDN をサービスの識別に使ってはならない（MUST NOT）」とし、6.4 は IP アドレスを `iPAddress` の `subjectAltName` と、バイト単位で比べる。廃止された RFC 6125 の 6.4.4 は、`subjectAltName` に DNS-ID などが無いときに限り、最後の手段として CN を見てよい（MAY）としていた。つまり「CN を使わない」は RFC 9525 の規則で、2026-12-17 に原文で確かめた。IP で繋ぐ試験があるので `IP:127.0.0.1` も入れた。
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
クライアント                                          サーバー
ClientHello  supported_versions, key_share,
             server_name (SNI), ALPN            ──→
                                                ←──  ServerHello  key_share
                                                     ── ここから暗号化 ──
                                                ←──  EncryptedExtensions（ALPN の返事）
                                                ←──  Certificate、CertificateVerify、Finished
Finished                                        ──→
アプリのデータ（GET /healthz …）                  ⇄    （応答のあと NewSessionTicket）
```

- `curl -v` の行（`transcripts/12` の 8）が、この順で出る: `Client hello (1)`、`Server hello (2)`、`Encrypted Extensions (8)`、`Certificate (11)`、`CERT verify (15)`、`Finished (20)`、そして応答のあとの `Newsession Ticket (4)`。`openssl s_client -trace`（`transcripts/12` の 3）は、`ClientHello` の拡張に `server_name`（長さ 14）と `application_layer_protocol_negotiation`（長さ 11）が見え、サーバーの ALPN の返事は **ServerHello の後ろの ApplicationData（暗号化された記録）の中**にあることを見せる。**平文で読めるのは、ClientHello と ServerHello までで、証明書もサーバーの ALPN の返事も暗号化されている**（TLS 1.2 では証明書が平文だった）。この「暗号化の始まる位置」の説明は、手元の出力からの読みで、2026-12-17 に RFC 9846 の本文と照らして、合っていた。1.3「ServerHello のあとの握手の messages は、すべて暗号化される」、2 章（図 1 は、`{}` を握手用の鍵で保護された messages とする。Key Exchange の段階、つまり ClientHello と ServerHello のあとは「すべて暗号化される」）、4.4（EncryptedExtensions と CertificateRequest は `server_handshake_traffic_secret` から作る鍵で暗号化）、4.3 の表 1（`application_layer_protocol_negotiation` は ClientHello（CH）と EncryptedExtensions（EE））。TLS 1.2 で証明書が平文だったことは、RFC 9846 の本文ではなく、1.3 の変更点の記述（1.3）からの読み。
- **ClientHello の `supported_versions`** が、本当の版の交渉の場所（`legacy_version` は古い装置のための見せかけ。RFC 9846 の 5.1 に、記録層の `legacy_record_version` は「deprecated and MUST be ignored for all purposes」とあり、付録 E も同じ。4.3.1 は、ClientHello に `supported_versions` があれば、サーバーは `legacy_version` を版の交渉に使ってはならず（MUST NOT）、`supported_versions` だけを使う（MUST）と言う）。**`key_share`** に、クライアントが先に鍵交換の材料を載せるので、鍵が 1 往復で決まる。手元の出力の群は `X25519MLKEM768`（`s_client` と `curl` の両方に出る名前。古典の X25519 と ML-KEM-768 の組。RFC 10024（Standards Track、2026-08。IETF の草案 draft-ietf-tls-ecdhe-mlkem-05 が RFC になったもの）の 4.1: クライアントの共有は「ML-KEM-768 の封入鍵（1184 バイト）と X25519 の共有（32 バイト）をつないだ」1216 バイト。名前の並びと逆に、ML-KEM が先。コード番号は 4588（0x11EC。7.1）。4.2: サーバーの共有は ML-KEM の暗号文（1088）と X25519（32）で 1120 バイト。2026-12-17 に原文で確かめた）。サイズが `ClientHello` 1578 バイトと大きいのは、この `key_share`（1258 バイト）のため。1258 は 2（一覧の長さ）+ 4 + 1216（この群の共有）+ 4 + 32（X25519 の共有）に当たる算術（2 つ目の共有の有無は `transcripts/12` の出力に出ていない。推定）。サーバーの `key_share` の 1124 は、4 + 1120 に一致する。
- **SNI**（[SNI](../../glossary/sni.md)、RFC 6066 の 3 章）: クライアントが接続したい**ホスト名**を、握手の最初（平文）で伝える拡張。1 つの IP アドレスで複数のサイトを出し分けるため（バーチャルホスト）。IP アドレスそのものは入れない。`handmade` は、**SNI を見ずに 1 枚の証明書を返す**。SNI を `other.invalid` にしても握手は通り（`transcripts/12` の 7）、**照合の失敗を決めるのはクライアント**（`-verify_hostname` を付けると `hostname mismatch`）。つまり SNI は「どの証明書を出すか」の道具で、サーバーが選ばなければ飾りになる。
- **ALPN**（[ALPN](../../glossary/alpn.md)、RFC 7301）: 同じポートで複数のアプリのプロトコルが動くとき、握手の中で合意する。クライアントは `h2,http/1.1` を提案し、サーバーが 1 つ選ぶ（`curl -v`: `ALPN: curl offers h2,http/1.1` → `ALPN: server accepted http/1.1` → `using HTTP/1.x`）。**握手に載せるので、追加の往復が要らない。** 4.5 で、これを `h2` が選ばれる形にする。
- **TLS 1.2 のクライアント**は通る（`-tls1_2`。`Protocol version: TLSv1.2`、`ECDHE-ECDSA-AES256-GCM-SHA384`）。**TLS 1.1 のクライアントは断られる**: `openssl s_client` の既定は 1.1 を話さない（`no protocols available`）ので、`-cipher 'ALL:@SECLEVEL=0'` でクライアントの制限を外すと、サーバーが `protocol version`（警告 70）で切る（`transcripts/12` の 5）。サーバーの標準エラーには `UNSUPPORTED_PROTOCOL`。
- 応答の `ETag`・`Content-Length` は、平文のときと同じ（TLS は HTTP の外側の層）。`Secure` 属性つきの Cookie を、`https://` で観察できる（6 章）。

### 鍵ログ（`SSLKEYLOGFILE`）

TLS 1.3 は、握手のあとの通信を暗号化し、使う鍵を**通信の外に出さない**。観察のために、鍵を**ファイルに書き出す**取り決めがある。複数の TLS 実装が非公式に採ってきた形式で、出力先を環境変数 `SSLKEYLOGFILE` で渡すことが多い（RFC 9850 の 1 章。2026-12-17 に確認）。`transcripts/12` の 11: `curl` が書いた行のラベルは、`CLIENT_HANDSHAKE_TRAFFIC_SECRET`・`SERVER_HANDSHAKE_TRAFFIC_SECRET`・`CLIENT_TRAFFIC_SECRET_0`・`SERVER_TRAFFIC_SECRET_0`・`EXPORTER_SECRET`。各行は、空白 1 つで区切った「ラベル、`client_random`（ClientHello の Random。16 進の 64 文字）、秘密（16 進）」（RFC 9850 の 2 章。ラベルの定義は 2.1）。`handmade` も同じ形式で書く（Python の `SSLContext.keylog_filename`。書き先のファイルは、先に `0600` で作る。S020 で直した。OpenSSL に任せると umask 次第で `0644` になり、他の利用者に鍵の秘密が読める）。

- **この値は秘密。** これがあれば、その接続のパケットを復号できる。エージェントは、鍵ログを `log/local/`（コミットしない）に置き、**値は文書にも転記に載せない**（`transcripts` は `<secret>`）。
- 復号して中身を見る（Wireshark に鍵ログを渡す）のは、**ユーザーが行う**（`tcpdump` の導入と Windows 側の Wireshark が要る）。エージェントは、鍵ログの生成までを用意する。**【未確認: Wireshark での復号は行っていない】**。
- 鍵ログの出典: RFC 9846 は、この形式を定めていない（`SSLKEYLOGFILE`・鍵ログの語が本文に無いことを、2026-12-17 に全文の検索で確かめた）。形式は RFC 9850 The SSLKEYLOGFILE Format for TLS（Informational、2026-07）が文書にしている。1.1 は、この仕組みを本番の系で使ってはならない（MUST NOT）と言う。NSS 側の文書は、推測した URL が 404 で開けなかった（RFC 9850 を出典にした）。出力（ラベルと形）は手元の実行と、RFC 9850 の 2.1 のラベル名が一致した。

## 3. DNS の問い合わせを UDP で組み立てる

`lab/dns_query.py`（標準ライブラリだけ）。問い合わせの組み立て `build_query` と、応答の読み取り `parse_message` は**バイト列だけを見る純関数**。ネットワークに出るのは `query()` だけ。形式は RFC 1035 の 4 章。

```text
ヘッダー 12 バイト: ID(2) | フラグ(2) | QDCOUNT(2) ANCOUNT(2) NSCOUNT(2) ARCOUNT(2)
フラグ: QR(1) Opcode(4) AA(1) TC(1) RD(1) RA(1) Z(3) RCODE(4)
質問:   名前 | 型(2) | クラス(2)        名前 = 長さ 1 バイト + ラベル の並び、最後は 00
答え:   名前 | 型(2) | クラス(2) | TTL(4) | RDLENGTH(2) | RDATA
```

`transcripts/13` の 1: `example.com` の A を送ると、**29 バイト**（`ca d6 01 00 00 01 …`: ID、フラグ `0100` = RD だけ、質問 1 つ）。返ってきた **61 バイト**は、フラグ `8180`（QR・RD・RA）、答え 2 件。答えの名前は **`c0 0c`**。

- **名前の圧縮**（RFC 1035 の 4.1.4）: 長さの上位 2 ビットが `11` なら、残りの 14 ビットが「メッセージの先頭からのずれ」。`c0 0c` は「12 バイト目」= 質問の `example.com`。名前を繰り返さないための仕組み。**ポインタは、ほかのポインタを指せる**ので、自分を指す輪を作れる（読み取りが終わらない）。`read_name` は、たどる回数を 32 に絞り、メッセージの外を指すポインタを拒む（試験: 輪、途中で切れた名前）。`transcripts/13` の 5（`lab/dns_fake.py`）は、CNAME の中身（`edge` + `c0 10`）と、次の答えの名前（`c0 2d` = CNAME の中身そのもの）を、ポインタ越しに読む例。
- **UDP と TC**: UDP のメッセージは 512 バイトまで（RFC 1035 の 4.2.1）で、超えると切り詰められて **TC ビット**が立つ。**EDNS0 の OPT** を付ければ大きくできる（`dig` は既定で付ける。`udp: 1232`）が、`dns_query.py` は付けない。TC が立ったら TCP で取り直すのが決まり（このツールは**取り直さず**、表示だけ: `transcripts/13` の `big.example.com`）。
- **型**: A（1）、NS（2）、CNAME（5）、SOA（6）、MX（15）、TXT（16）、AAAA（28）、OPT（41）、**HTTPS（65）**。A・AAAA・CNAME・NS は中身を読み、**HTTPS は優先度・宛先・`alpn`・`ipv4hint`・`ipv6hint` まで読む**（それ以外の鍵は 16 進）。SOA・MX・TXT は 16 進のまま。
- **HTTPS レコード**（[HTTPS レコード](../../glossary/dns-https-record.md)、RFC 9460）: `1 . alpn=h3,h2 ipv4hint=… ipv6hint=…`（`transcripts/13` の 2）。先頭の `1` は SvcPriority（0 は別名の指示、それ以外は「この宛先の接続の情報」）、`.` は TargetName（「この名前自身」）、`alpn=h3,h2` は「この宛先は HTTP/3 と HTTP/2 を話す」。**接続する前に**、クライアントが「最初から h3 で行ける」と知れる。`Alt-Svc`（4.5）が、一度つないだあとで知らせるのと対になる。

### 再帰とリゾルバ

`dns_query.py` は **スタブリゾルバ**（自分では引き切らない）として、`1.1.1.1`（**再帰リゾルバ**。[リゾルバ](../../glossary/dns-resolver.md)）に **RD（再帰を望む）= 1** で聞く。再帰リゾルバが、ルート → TLD → 権威サーバーと順にたどって答えを集め、**RA（再帰が使える）= 1** で返す（手元の応答のフラグ `8180`）。`dig @1.1.1.1 … +norecurse` は、たどらずにキャッシュだけを聞く形だが、**今回は外への回数を絞るため行っていない**。ルートからたどる `dig +trace` も、外へ多数の問い合わせを出すので行っていない（**【未確認: 再帰のたどり方の実際の出力は取っていない】**）。

`dig` の出力との突き合わせ（`transcripts/13` の 3）: 同じ `example.com` の A に、`dig` は `ad`（検証済み）フラグと `OPT PSEUDOSECTION`（EDNS0）を付けて表示する。ほかに、TTL と順序は取得のたびに変わる。`dig` の HTTPS の表示は `alpn="h3,h2"`（引用符つき）で、`dns_query.py` は `alpn=h3,h2`。

**`www.example.com` は CNAME を持たなかった**（A が直接返った）。CNAME の解読は、`lab/dns_fake.py`（`127.0.0.1` の応答役）と、固定のバイト列の単体試験で確かめた。

## 4. フォワードプロキシ `lab/proxy.py`

[フォワードプロキシ](../../glossary/forward-proxy.md)は、**クライアントが選んで**使う仲介役（RFC 9110 の 3.7）。クライアントは要求の対象を 2 通りで書く。

| 要求 | 対象の形 | プロキシがすること |
| --- | --- | --- |
| `GET http://127.0.0.1:8004/healthz HTTP/1.1` | **absolute-form**（RFC 9112 の 3.2.2） | 宛先に繋ぎ、対象を origin-form（`/healthz`）に直して送り、応答を返す |
| `CONNECT localhost:8444 HTTP/1.1` | **authority-form**（同 3.2.3）。`host:port` だけ | 宛先に繋ぎ、`200 Connection Established` を返し、**以後はバイト列を写すだけ** |

- **absolute-form は、プロキシに話すときの形**。プロキシが宛先を知るには、対象に宛先が要る。`curl -x` の出力（`transcripts/14` の 1）: `> GET http://127.0.0.1:8004/healthz HTTP/1.1`、`> Proxy-Connection: Keep-Alive`。**origin server は absolute-form も受けなければならない**（RFC 9112 の 3.2.2: "A server MUST accept the absolute-form in requests"）が、`handmade` は受けず 400 にする（`transcripts/14` の 2）。これは **この実装の既知の不足**（`http.py` の `shortcut:`）。
- **`CONNECT` と TLS**（[CONNECT メソッド](../../glossary/http-connect.md)、RFC 9110 の 9.3.6）: `https://` の宛先は、プロキシが HTTP を読めないので、`CONNECT` で**トンネル**を開けてもらい、その中でクライアントが宛先と TLS を張る。`transcripts/14` の 3: `CONNECT localhost:8444` → `200 Connection Established` → その上で `ALPN: server accepted http/1.1`、`SSL certificate verified`。**証明書の検証は、クライアントと宛先の間で行われる**。プロキシは暗号文を写すだけで、中身も証明書も見ない（見られない）。2xx のあと、プロキシは「トンネルモード」に入る（RFC 9110 の 9.3.6）。片側が送信を閉じても（半閉じ）、もう一方の残りは届ける: 閉じた側は監視から外し、相手へ送信の終わり（`shutdown(SHUT_WR)`）を伝え、両方が閉じるまで続ける（S020 で直した。それまでは、片側の終わりで両方を閉じていて、半閉じの後に来る応答を落としていた）。
- **`Via`**: RFC 9110 の 7.6.3 は、プロキシは転送する各メッセージに適切な `Via` を付けなければならない（"A proxy MUST send an appropriate Via header field … in each message that it forwards"）と言う。`proxy.py` は、要求と応答に `Via: 1.1 lab-proxy` を付ける（`transcripts/14` の 1）。**ホップごとのヘッダー**（`Connection`・`Proxy-Connection`・`Keep-Alive`・`Proxy-Authorization`）は、次へ渡さず、`Connection: close` に付け替える。
- **転送する前に頭を確かめる**（S020 で足した）。単独の CR・LF を含む行（`handmade/http.py` と同じ規則）、折り返し、名前が不正な行、`Content-Length` の重複や数字でない値は、上流へつなぐ前に 400。値の途中の LF の後ろに `Transfer-Encoding: chunked` を隠した要求は、LF を行末と読む上流には本物のヘッダーになるので、上流には届けない。本文のあとに続く余分なバイトも、上流へは送らない（上流の次の要求として読まれないように）。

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
| `proxy` | `Connection: close` の 1 往復だけ（持続的接続なし）。chunked の**要求**の本文は 501。`Connection` に挙げられた名前のヘッダーは消さない（RFC 9110 の 7.6.1）。認証なし。ログは標準エラー。IPv6 の中継先は `[::1]` の書式だけ受ける | プロキシを道具にするとき |
| `proxy` | `localhost` の名前解決を OS に任せる（`localhost` が `127.0.0.1` 以外を指す設定だと、許可リストの意図を外れる） | 許可を IP アドレスで持つ |

## 6. ブラウザーでの観察（ユーザーが行う）

**エージェントはブラウザーを使わない。** 結果の欄は、観察した人が埋める。「予測」は、仕様と実装から導いた予想で、観察の結果ではない。

```bash
cd src/Python/wiki-handmade
SEED=../../../spec/wiki/seed.json; C=../../../log/local/certs
PORT=8444 WIKI_DB=/tmp/wiki-tls.db WIKI_SEED=$SEED HANDMADE_TLS_CERT=$C/cert.pem HANDMADE_TLS_KEY=$C/key.pem python3 -m handmade
```

Windows のブラウザーから WSL の `127.0.0.1:8444` に届くかは、WSL2 のネットワーク（NAT かミラー）による【未確認】。届かなければ、ここで止めて報告する。

| 手順 | 開く URL | 見る場所 | 予測 | 結果 |
| --- | --- | --- | --- | --- |
| a | `https://localhost:8444/healthz` | アドレスバー | 「保護されていない通信 / 証明書が信頼されない」の警告が出る（自己署名。`--cacert` を付けない `curl` と同じ理由） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| b | a で警告を越えたあと、開発者ツールの Network の Protocol 列 | `http/1.1` | `http/1.1`（このサーバーは h2 を名乗らない） | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| c | 開発者ツールの Security（または証明書の表示） | 版・暗号スイート・証明書の持ち主 | TLS 1.3、`CN=localhost` | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| d | `https://127.0.0.1:8444/lab/cookie?value=hello&prefix=host&secure=1&path=/` | Cookies | `__Host-lab` が**保存される**（`https`、`Secure`、`Path=/`、`Domain` なし）。4.3 で `http://127.0.0.1` では不明だった行 | 【未確認: ブラウザーでの観察はユーザーが行う】 |
| e | `http://127.0.0.1:8444/healthz`（`http` で TLS のポートへ） | 画面 | 接続が切れる（サーバーの標準エラーに `HTTP_REQUEST`） | 【未確認: ブラウザーでの観察はユーザーが行う】 |

観察のあと、ターミナルは `Ctrl-C` で止める。

## 小演習

1. **DNS のバイト列を読む。** `transcripts/13` の 1 の「受けた 61 バイト」を、手でヘッダー・質問・答えに分け、答えの名前 `c0 0c` が指す場所と、`00 04` が何かを説明する（答え: 12 バイト目の質問の名前。RDLENGTH = 4 = IPv4 アドレスの長さ）。
2. **許可リストを破る試み。** `proxy.py` を起こし、`CONNECT evil.localhost:8444`、`GET http://localhost.example.com/`、`CONNECT 127.0.0.2:8444` を送る。どれが 403 か（答え: すべて 403。完全一致だけ通す。`127.0.0.2` も loopback だが、許可リストの文字列に無い）。
3. **ALPN を変える。** `handmade/server.py` の `set_alpn_protocols(["http/1.1"])` を `["h2", "http/1.1"]` に直して `curl --http2` を当てると、何が起きるか（予測: curl が `h2` を選び、サーバーは HTTP/2 の前置き `PRI * HTTP/2.0` を HTTP/1.1 として読んで 400 か 505。S024 で確かめた: サーバーは 505 を記録し、curl には接続のリセットに見えた。[4.5](4-5-http2-http3.md) の 7 章）。作業用の写しで行い、元に戻す。

## 試験

```bash
mise run handmade:test                        # 4.1〜4.4 の全部。標準の unittest だけ。外へ出ない
mise run wiki:test src/Python/wiki-handmade   # reached L1 (target L1)。TLS の設定が無ければ、平文のまま
```

`tests/test_tls_dns_proxy.py`: DNS（問い合わせのバイト列、名前の圧縮、A・AAAA・CNAME・HTTPS、TC、NXDOMAIN、壊れたメッセージ、ポインタの輪、`127.0.0.1` の UDP の応答役との 1 往復と、ID が違う偽の応答の無視）。TLS（TLS 1.3 と ALPN と 1 往復、TLS 1.2 のクライアント、TLS 1.1 のクライアントの拒否、信頼されない証明書、平文のクライアント、鍵ログ、片方だけの指定）。プロキシ（absolute-form の書き換えと `Via`、ホップごとのヘッダーの除去、許可リストの外の 403、400・501・502、単独の CR・LF と `Content-Length` の不正で 400 になり上流へ何も届かないこと、本文のあとの余りを送らないこと、半閉じの後の応答が届くこと、`CONNECT` で TLS を通す）。鍵ログのファイルの権限（`0600`）。TLS の試験は、証明書をその場で作る（`openssl` が無ければ飛ばす）。

## 出典

確認日は 2026-12-16（URL を開いて確かめた範囲。長いページは、先頭からの一部だけを読んだものがある）。2026-12-17 に原文を読み直したものは、各項に日付を付けた。

- RFC 9846 TLS 1.3（Standards Track、2026-07、RFC 8446 を廃止）: <https://www.rfc-editor.org/rfc/rfc9846.html>（2026-12-17 に読んだのは 1.3、2、4.2.2、4.3（表 1）、4.3.1、4.3.8、4.4、4.5.1.2、5.1、付録 E。ほかの章は読んでいない）
- RFC 9525 Service Identity in TLS（Standards Track、2023-11。RFC 6125 を廃止。2026-12-17 に 2 章・6.4 を読んだ）: <https://www.rfc-editor.org/rfc/rfc9525.html>、RFC 6125（廃止済み。2026-12-17 に 6.4.4 を読んだ）: <https://www.rfc-editor.org/rfc/rfc6125.html>
- RFC 10024 Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3（Standards Track、2026-08。2026-12-17 に 4.1・4.2・7.1 を読んだ）: <https://www.rfc-editor.org/rfc/rfc10024.html>
- RFC 9850 The SSLKEYLOGFILE Format for TLS（Informational、2026-07。2026-12-17 に 1 章・2 章を読んだ）: <https://www.rfc-editor.org/rfc/rfc9850.html>
- RFC 7301 ALPN（Standards Track、2014-07）: <https://www.rfc-editor.org/rfc/rfc7301.html>
- RFC 6066 TLS Extensions（2011-01）3 Server Name Indication: <https://www.rfc-editor.org/rfc/rfc6066.html#section-3>（2026-12-17 に rfc-editor.org の RFC 情報で確認: RFC 8446・8449・9325・9846 に更新されている。廃止はされていない）
- RFC 1035 Domain Names - Implementation and Specification（1987-11）4.1.1 Header、4.1.4 Message compression、4.2.1 UDP usage（512 バイト）: <https://www.rfc-editor.org/rfc/rfc1035.html>
- RFC 9460 SVCB と HTTPS レコード（Standards Track、2023-11）: <https://www.rfc-editor.org/rfc/rfc9460.html>
- RFC 9499 DNS Terminology（BCP 219、2024-03）6 DNS Servers and Clients: <https://www.rfc-editor.org/rfc/rfc9499.html>
- RFC 9110 HTTP Semantics 3.7 Intermediaries、7.6.3 Via、9.3.6 CONNECT: <https://www.rfc-editor.org/rfc/rfc9110.html>
- RFC 9112 HTTP/1.1 3.2.2 absolute-form、3.2.3 authority-form: <https://www.rfc-editor.org/rfc/rfc9112.html>
- RFC 9931 Security Considerations for Optimistic Protocol Transitions in HTTP/1.1（Standards Track、2026-03。RFC 9112 を更新）。8 章は、CONNECT を断るプロキシサーバーは、基になる接続を閉じなければならない（MUST）とする。`lab/proxy.py` は、1 つの要求を処理するたびに接続を閉じる（断るときの応答は `Connection: close`）ので、この規則に反しない（2026-12-17 に原文とコードで確認）: <https://www.rfc-editor.org/rfc/rfc9931.html>
- MDN（日本語）: プロキシーサーバーとトンネリング <https://developer.mozilla.org/ja/docs/Web/HTTP/Guides/Proxy_servers_and_tunneling>、CONNECT <https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Methods/CONNECT>

【未確認】

- **ブラウザーでの観察の全部**（6 章の表）。Windows のブラウザーから WSL の `127.0.0.1` に届くか。
- Wireshark での鍵ログによる復号（ユーザーが行う）。
- 再帰リゾルバのたどり方の実出力（`dig +trace`・`+norecurse` は、外への通信の回数を守るため行っていない）。

## English summary

Section 4.4 wraps the hand-made server in TLS with the standard `ssl` module when `HANDMADE_TLS_CERT` and `HANDMADE_TLS_KEY` are both set (TLS 1.2 or later, ALPN `http/1.1` only, optional key log through `SSLKEYLOGFILE`; plain HTTP stays the default so the contract tests are unchanged), observes the TLS 1.3 handshake with `openssl s_client` and `curl -v`, builds and parses DNS messages over UDP by hand (`lab/dns_query.py`: name compression, the TC bit, A/AAAA/CNAME/HTTPS), and adds a forward proxy (`lab/proxy.py`) that forwards absolute-form requests and `CONNECT` tunnels, but only to an allow-list (default: `127.0.0.1` and `localhost`; everything else gets 403 before any connection is attempted). The only traffic that left the machine was 6 DNS queries to the public resolver 1.1.1.1 for `example.com` and `www.example.com`. Certificates are self-signed and generated under `log/local/` (never committed). Browser observations are listed with predictions and marked unconfirmed.
