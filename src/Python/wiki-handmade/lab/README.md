# lab/（4.4 TLS・DNS・プロキシの観察の手順）

標準ライブラリだけの小さな道具 3 つ。解説は [4.4 TLS・DNS・プロキシ](../../../../content/chapters/04-web-protocols/4-4-tls-dns-proxy.md)、観察の出力は `content/chapters/04-web-protocols/transcripts/12`〜`14`。**手順の中の通信は、すべて `127.0.0.1` に限る。** 例外は DNS の問い合わせだけで、公開のリゾルバ（`1.1.1.1`）に予約済みの名前（`example.com` など）を、**数回**送ってよい（`doc/plan/README.md` の 7.8）。

| ファイル | 中身 |
| --- | --- |
| `dns_query.py` | DNS の問い合わせを組み立てて UDP で送り、応答を読む。`--server` は必須 |
| `dns_fake.py` | `127.0.0.1` の UDP の応答役。CNAME、`TC=1`、NXDOMAIN の固定の応答を返す（外へ出ない） |
| `proxy.py` | フォワードプロキシ。`127.0.0.1` だけで待つ。中継先は許可リスト（既定 `127.0.0.1`・`localhost`）だけで、外は 403 |

以下は `src/Python/wiki-handmade` で実行する。

## 1. 証明書（自己署名。コミットしない）

```bash
mkdir -p ../../../log/local/certs     # log/local/ は .gitignore 済み
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
  -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 \
  -keyout ../../../log/local/certs/key.pem -out ../../../log/local/certs/cert.pem
```

**秘密鍵と証明書はコミットしない。** `log/local/` の外に置かない。

## 2. TLS で起動して観察する

```bash
C=../../../log/local/certs
PORT=8444 WIKI_DB=/tmp/wiki-tls.db WIKI_SEED=../../../spec/wiki/seed.json \
  HANDMADE_TLS_CERT=$C/cert.pem HANDMADE_TLS_KEY=$C/key.pem python3 -m handmade     # 別の端末で
printf 'GET /healthz HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n' | \
  openssl s_client -connect 127.0.0.1:8444 -servername localhost -alpn http/1.1 -CAfile $C/cert.pem -brief
openssl s_client -connect 127.0.0.1:8444 -servername localhost -alpn http/1.1 -CAfile $C/cert.pem -trace </dev/null | grep -E 'ClientHello|ServerHello|extension_type'
curl -v --cacert $C/cert.pem https://localhost:8444/healthz
curl --http2 -sv -o /dev/null --cacert $C/cert.pem https://localhost:8444/healthz 2>&1 | grep -E 'ALPN|using HTTP'
openssl s_client -connect 127.0.0.1:8444 -tls1_2 -CAfile $C/cert.pem -brief </dev/null    # 1.2 は通る
```

`-k` や `--insecure`（検証をやめる）は使わない。信頼するのは `--cacert` で渡した証明書だけ。

### 鍵ログ

```bash
SSLKEYLOGFILE=../../../log/local/keys.log curl -s -o /dev/null --cacert $C/cert.pem https://localhost:8444/healthz
awk '{print $1}' ../../../log/local/keys.log      # ラベルだけ見る
```

鍵ログの**値は秘密**（その接続の暗号を解ける）。`log/local/` に置き、文書やチャットに貼らない。サーバ側にも書かせるなら、起動に `SSLKEYLOGFILE=…` を足す（`handmade` は、そのファイルを先に `0600` で作る。前からあるファイルも `0600` にする）。Wireshark での復号は、ユーザーが行う（解説の 2 章）。

## 3. DNS

```bash
python3 -I lab/dns_query.py example.com A --server 1.1.1.1 --hex     # 外へ出る（1 回）。--hex で、送受信のバイト列
python3 -I lab/dns_query.py example.com HTTPS --server 1.1.1.1       # 型 65。alpn と ipv4hint・ipv6hint まで読む
dig @1.1.1.1 example.com A +tries=1 +retry=0                         # 比べる。外へ出る（1 回）
# 手元だけ（外へ出ない）:
python3 -I lab/dns_fake.py --port 5353                               # 別の端末で
python3 -I lab/dns_query.py www.example.com A --server 127.0.0.1 --port 5353 --hex   # CNAME と圧縮ポインタ
python3 -I lab/dns_query.py big.example.com A --server 127.0.0.1 --port 5353         # TC=1
```

**外への問い合わせは、`dig` と `dns_query.py` を合わせて 10 回以内**に収める。`dig` には `+tries=1 +retry=0` を付け、再送で回数が増えないようにする。`dig +trace`（ルートからたどる。外へ多数出る）は使わない。問い合わせる名前は、予約済みの `example.com`・`example.org`・`example.net` とそのサブドメインだけ。

## 4. プロキシ

```bash
python3 -I lab/proxy.py --port 8008                                  # 別の端末で。127.0.0.1 だけで待つ
PORT=8004 WIKI_DB=/tmp/wiki-a.db WIKI_SEED=../../../spec/wiki/seed.json python3 -m handmade   # 別の端末で（平文の中継先）
curl -sv -o /dev/null -x http://127.0.0.1:8008 --noproxy '' http://127.0.0.1:8004/healthz    # absolute-form
curl -sv -o /dev/null -x http://127.0.0.1:8008 --noproxy '' --cacert $C/cert.pem https://localhost:8444/healthz   # CONNECT のあとに TLS
curl -si -x http://127.0.0.1:8008 --noproxy '' http://example.com/ | head -3            # 許可リストの外: 403（接続しない）
```

`--noproxy ''` は、環境変数 `no_proxy` の指定を外すため。`--allow <ホスト名>` で許可リストに足せるが、**足したホストへの通信は、その範囲を決めた人の責任**（外のホストに TLS や HTTP を送らない、という手順上の決まりがある）。

## 試験

`mise run handmade:test`（`tests/test_tls_dns_proxy.py`）。DNS は固定のバイト列と `127.0.0.1` の UDP の応答役だけで、外へは出ない。TLS の試験は、証明書を一時フォルダに作る（`openssl` が無ければ飛ばす）。

## English summary

Three small standard-library tools for section 4.4. `dns_query.py` builds a DNS query by hand, sends it over UDP and parses the answer (name compression, the TC bit, A/AAAA/CNAME/HTTPS). `dns_fake.py` is a local UDP responder on `127.0.0.1` with canned answers (CNAME, truncated, NXDOMAIN). `proxy.py` is a forward proxy that handles absolute-form requests and `CONNECT`; it listens on `127.0.0.1` only and refuses (403) any target outside its allow-list (default `127.0.0.1`, `localhost`) before connecting. Everything runs on `127.0.0.1`, except at most a handful of DNS queries to a public resolver for reserved names (`example.com`...). Self-signed certificates and key logs go under `log/local/` and are never committed.
