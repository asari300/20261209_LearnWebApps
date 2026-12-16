# wiki-stdlib（用語集 Wiki の基準実装）

フレームワークを使わず、Python の標準ライブラリ（`wsgiref`・`sqlite3`・`html`・`secrets` など）だけで、[契約](../../../spec/wiki/README.md)の L0〜L2 を満たす実装。ほかのフレームワークの実装が「何を肩代わりしてくれているのか」を比べるときの物差しになる。

| ファイル | 中身 |
| --- | --- |
| `app.py` | 実装のすべて（1 ファイル）。DB → 検証 → JSON → HTML → 経路の順に読める |
| `app.toml` | メタ情報と起動のコマンド（形は契約の 13） |
| `tests/test_app.py` | 契約テスト（Hurl）が当てない入力の試験（`Content-Length` の誤り、桁あふれ、深い入れ子、孤立サロゲート、長すぎる `q`、何も送らない接続）。標準ライブラリだけ |
| `schema.sql` | `spec/wiki/schema.sql` の写し（起動時に、DB が空なら適用する） |
| `wiki.css` | `spec/wiki/assets/wiki.css` の写し（`/assets/wiki.css` で配る） |

## 動かす

```bash
cd src/Python/wiki-stdlib
PORT=8000 WIKI_DB=/tmp/wiki.db WIKI_SEED=../../../spec/wiki/seed.test.json python3 -I app.py
# http://127.0.0.1:8000/terms
```

`HOST` の省略は `127.0.0.1`。`WIKI_DB` の省略は、カレントの `wiki.db`（`.gitignore` 済み）。

## 契約テスト

```bash
mise run wiki:test src/Python/wiki-stdlib   # L0 → L1 → L2。終了コード 0 なら L2 まで通った
```

```bash
cd src/Python/wiki-stdlib && python3 -I -m unittest discover -s tests   # app.py の単体の試験
```

## 読みどころ

- **検索**: `LIKE ... ESCAPE '\'` と、`%`・`_`・`\` のエスケープ（`like_pattern`）。外すと `q=%` が全件に一致する。
- **SQL**: 値は必ずプレースホルダ（`?`）で渡す。文字列に連結しているのは、固定の `WHERE` の断片だけ。
- **関係**: 保存は 5 種の 1 行ずつ。`get_term` が逆向きを導く。対称の関係は `source < target` の 1 行にし、置き換え（`save_term`）はこの語を含む組をすべて入れ替える。
- **検証**: `validate` が JSON と HTML のフォームで共通。エラーは `(field, code)` の組。
- **HTML のエスケープ**: 画面に出す値はすべて `esc()` を通す。
- **CSRF**: Cookie とフォームの隠し入力に同じトークンを入れ、POST で `hmac.compare_digest` で照合する（double submit cookie、`SameSite=Lax`）。JSON の API は `Content-Type` が `application/json` でなければ 415 にして守る。既知の限界は `app.py` の `shortcut:` のコメントにある（ログインを足す L3 で、セッションに結びつけた署名つきのトークンにする）。
- **PRG**: 書き込みの成功は 303 で GET に移す。

## English summary

The reference implementation of the glossary wiki contract (levels L0 to L2) using only the Python standard library: a single-file WSGI app on `wsgiref` with `sqlite3`. It is the yardstick that framework implementations are compared with. Run it with `PORT`, `WIKI_DB` and `WIKI_SEED` set (`python3 -I app.py`), and test it with `mise run wiki:test src/Python/wiki-stdlib`. CSRF protection uses a double-submit cookie; the JSON API requires `Content-Type: application/json`. `schema.sql` and `wiki.css` are copies of the files in `spec/wiki/`.
