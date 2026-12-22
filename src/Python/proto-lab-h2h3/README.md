# proto-lab-h2h3

第 4 章 4.5「HTTP/2 と HTTP/3 の観察」の実験台。小さな ASGI アプリを [Hypercorn](https://pypi.org/project/hypercorn/) で動かし、同じ応答を HTTP/1.1・HTTP/2・HTTP/3 で出す。解説は [4-5-http2-http3.md](../../../content/chapters/04-web-protocols/4-5-http2-http3.md)。

**用語集 Wiki の実装ではない**ので、`app.toml` は置かず、契約テストの対象外。学習用で、`127.0.0.1` だけで待ち受ける。

| ファイル | 中身 |
| --- | --- |
| `app.py` | `/`、`/delay/<ミリ秒>`（上限 2000）。本文に、来た HTTP の版を書く |
| `frames.py` | h2c の客。1 本の接続で複数のパスを頼み、フレームを 1 枚ずつ表示する |
| `sizes.py` | HPACK と QPACK の圧縮後のバイト数（通信しない） |
| `tests/test_protocols.py` | h1・h2・h2c・h3 の試験 |

## 動かし方

このフォルダで実行する。証明書は自己署名で、`log/local/certs/`（コミットしない）に作る。

```bash
uv sync --locked
C=$(git rev-parse --show-toplevel)/log/local/certs; mkdir -p "$C"
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost,IP:127.0.0.1 -keyout "$C/key.pem" -out "$C/cert.pem"
uv run --locked hypercorn --workers 0 --certfile "$C/cert.pem" --keyfile "$C/key.pem" \
  --bind 127.0.0.1:8443 --insecure-bind 127.0.0.1:8080 --quic-bind 127.0.0.1:8443 app:app
```

別の端末で（`C` は同じもの）。

```bash
curl -v --http1.1    --cacert "$C/cert.pem" https://localhost:8443/
curl -v --http2      --cacert "$C/cert.pem" https://localhost:8443/
curl -v --http3-only --cacert "$C/cert.pem" https://localhost:8443/   # curl -V の Features に HTTP3 が要る
curl -v --http2-prior-knowledge http://127.0.0.1:8080/
uv run --locked python -I frames.py 8080 /delay/300 /delay/100 /
```

止めるのは `Ctrl-C`。試験は `mise run h2h3:test`。

## Summary (English)

A small ASGI app served by Hypercorn over HTTP/1.1, HTTP/2 (`h2`, `h2c`) and HTTP/3 on `127.0.0.1` only, for observing protocol differences (chapter 4.5). It is not an implementation of the glossary wiki contract, so it has no `app.toml`. `frames.py` prints HTTP/2 frames one by one; `sizes.py` compares HPACK and QPACK output sizes. Tests use Python clients (`http.client`, `h2`, `aioquic`), not curl.
