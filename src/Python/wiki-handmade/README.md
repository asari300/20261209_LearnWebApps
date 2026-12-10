# wiki-handmade（生のソケットから作る HTTP/1.1）

第 4 章の学習用の実装。フレームワークも `http.server` も使わず、標準ライブラリの `socket` だけで HTTP/1.1 のサーバを 4 段階で作る。解説は [4.1 ソケットから HTTP/1.1](../../../content/chapters/04-web-protocols/4-1-socket-http1.md)。

**今あるのは 4.1 の `steps/` だけ。** ミニフレームワーク `handmade/`（ルータ、ミドルウェア、用語集の L0・L1）、`app.toml`、契約テストは 4.2 以降で足す。外へ出さない学習用で、`127.0.0.1` だけで待つ。

| ファイル | 中身 |
| --- | --- |
| `steps/01_echo.py` | TCP の受け付けと、バイト列のエコー（HTTP はまだ無い） |
| `steps/02_fixed_response.py` | 空行まで読んで、固定の HTTP/1.1 の応答を返す |
| `steps/03_parse.py` | 要求行・ヘッダ・本文の解析、大きさの上限、400 などのエラー、読み込みの制限時間 |
| `steps/04_keepalive.py` | 持続接続、chunked（要求と応答）、接続ごとのスレッド（上限 16） |
| `tests/test_steps.py` | 解析・chunked・keep-alive・各段の起動の試験（`unittest`） |
| `pyproject.toml` | `dependencies = []`。Python の版と lock のためだけに置く（パッケージではない） |

## 動かす

```bash
cd src/Python/wiki-handmade
python3 -I steps/04_keepalive.py 8004     # ポートは引数か環境変数 PORT。0 なら空きポート
curl -v http://127.0.0.1:8004/info
```

## 試験

```bash
mise run handmade:test    # uv run --locked python -I -m unittest discover -s tests
```

## English summary

A learning implementation for chapter 4: an HTTP/1.1 server built in four steps from a raw TCP socket, using only the Python standard library (`dependencies = []`). Step 1 echoes bytes, step 2 returns a fixed response, step 3 parses requests (limits, 400/414/431/505, `Content-Length` vs `Transfer-Encoding`, read deadline), and step 4 adds persistent connections, chunked coding and a 16-thread cap. Each file runs on its own: `python3 -I steps/04_keepalive.py 8004`; port `0` picks a free one. Tests use `unittest` (`mise run handmade:test`). The mini-framework `handmade/`, `app.toml` and the contract tests come in section 4.2.
