# S019 `contract-tests-harden`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s019-contract-tests-harden` |
| worktree | `.git-worktree/s019-contract-tests-harden` |
| 章と節 | 第 0 章（契約テストと基準実装の補強） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

監査で見つかった問題のうち、契約テストと基準実装の分を直す。CSRF の試験、属性の `"` のエスケープ、上限ちょうどの受理、404 → 422 の優先、契約の版の照合、`run.py` の未使用の定数、基準実装の堅牢化（`Content-Length`、ソケットのタイムアウト、桁あふれ、深い入れ子と孤立サロゲート、長すぎる `q`）。

## 決めたこと

- 版は 1.1.0 → **1.1.1（修正）**。契約の文面（README 6.2・7）は変えていない。試験を、すでに書いてある文面に追いつかせただけで、文面どおりの実装は落ちない。README 12 の「修正」の行に「試験を文面に合わせて厳しくする直し」を足した。
- CSRF の「別のクライアント」は、Hurl の Cookie が host ごとに分かれることを使う。`run.py` が Hurl の変数 `base_alt`（`http://localhost:<port>`、同じサーバ）を足した。Hurl の `[Options]` に Cookie を使わない指定が無く、`Cookie:` ヘッダや `[Cookies]` は、保管庫の Cookie と二重に送られて、実装によって読み方が変わるため。
- 長すぎる `q`、桁あふれ、深い入れ子、孤立サロゲート、`Content-Length`、タイムアウトは、契約に定めが無い（または L1 の `wiki-handmade` に当たる）ので、Hurl でなく `src/Python/wiki-stdlib/tests/test_app.py`（`unittest`）に置いた。
- `page` の上限は 2**58（`(page - 1) * 20` が 2**63 に収まる）。`offset` は 2**62。
- 孤立サロゲートは、`json.loads` を通ったあとに `json.dumps(...).encode()` を試して `UnicodeEncodeError`（`ValueError` の子）にして 400 にする。
- `schema.sql` の 3 つの写し、`seed.schema.json`、`wiki-handmade` の `handmade/app.py` の `contract` と `tests/test_handmade.py` の期待値は、版の数字だけ直した（`spec:check` が写しの一致を見るため。handmade の試験は版を文字列で比べているため）。

## やったこと

- `spec/wiki/tests/l2_errors.hurl`: HTML 403 に、別のクライアントのトークン・Cookie を持たないクライアントの 5 件、`PUT /api/terms/no-such-term` の `{}` と HTML の `POST /terms/no-such-term` の不正な本文で 404、422 の再表示（作成・更新）の属性の `"` を足した。
- `spec/wiki/tests/l2_write.hurl`: 上限ちょうど（`ja`・`en`・`yomi` が 100 字、`definition` が 500 字、別名 10 個で各 100 字。多バイトの字）の作成と置き換え、編集のフォームと詳細の属性の `"`。
- `spec/wiki/run.py`: 未使用の `STORED`・`SYMMETRIC` を削除（ツリー全体の grep で、使っているのは基準実装の `app.py` の自前の定義だけ）。`base_alt` を足した。
- `spec/wiki/tools/check_spec.py`: 版の照合（`info.version`・`Health.contract` の `const`・README の見出し）。README 11 の列挙に、これと、すでにあった原稿の分類の検査を足した。
- `src/Python/wiki-stdlib/app.py`: `Req.body` の `CONTENT_LENGTH`（数字以外は 400、桁が多ければ 413）、`Handler`（`timeout = 10`）、`int_arg` の上限、`json_body` の `RecursionError` と孤立サロゲート、`search` の長すぎる `q`。
- `src/Python/wiki-stdlib/tests/test_app.py`: 6 件。`README.md` に実行方法を足した。
- 版: `openapi.yaml`（3 か所）、`l0_health.hurl`、README（見出し・冒頭・英語の要約・履歴）、`app.py`、`CLAUDE.md` の 4 章、`schema.sql` の 3 つ、`seed.schema.json`、`wiki-handmade`（上記）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `mise run check` | 終了コード 0（`wiki-stdlib` は L2、`wiki-handmade` は L1。`wiki:selftest`、`spec:check`、`spec:lint`、`handmade:test` 136 件、`seedtest` を含む） | ○ |
| Hurl の要求数 | 前 253（2 + 46 + 103 + 102）→ 後 270（2 + 46 + 110 + 112） | ○ |
| 壊した写しで落ちる（固定トークン） | `l2_errors.hurl` の CSRF の節 `POST {{base_alt}}/terms` が 303（403 のはず） | ○ |
| 壊した写しで落ちる（`quote=False`） | `l2_write.hurl` の属性の節 `GET /terms/x-attr/edit` の `input[@name='ja']/@value` が空 | ○ |
| 壊した写しで落ちる（上限を 1 厳しく） | `ja`・`en`・`yomi` 99、`definition` 499、別名 9 個、別名 99 字の 4 通りとも `l2_write.hurl` の上限ちょうどの POST が 422 | ○ |
| 壊した写しで落ちる（順の入れ替え） | JSON は `l2_errors.hurl` の `PUT /api/terms/no-such-term` の `{}` が 422、HTML は `POST /terms/no-such-term` の不正な本文が 422 | ○ |
| 新しい `unittest` が、直す前の `app.py` で落ちる | 6 件中 6 件が落ちる（直したあとは 6 件とも通る） | ○ |
| `test_app.py` の実行 | `cd src/Python/wiki-stdlib && python3 -I -m unittest discover -s tests`。`mise.toml` には未登録（別のセッション） | ○ |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- `test_app.py` を `mise run check` に載せる（`mise.toml` は別のセッションが直している）。
- 「別のクライアント」の試験は、`localhost` が `127.0.0.1` と同じサーバに届くことに頼る（IPv6 の `::1` が先に引かれても、curl が IPv4 に戻る）。
- 長すぎる `q` の 0 件は `wiki-stdlib` だけ。`wiki-handmade` は未確認（触れない範囲）。
