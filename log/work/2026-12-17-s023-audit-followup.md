# S023 `audit-followup`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s023-audit-followup` |
| worktree | `.git-worktree/s023-audit-followup` |
| 章と節 | 第 0 章・第 4 章（監査の直し S019〜S022 の後始末） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

基準実装の単体試験を `check` に入れる、`wiki-handmade` の長すぎる `q` の確認、古い記述 2 か所の修正、`CLAUDE.md` を実態に合わせる。最小の変更で。

## 決めたこと

- タスク名は `stdlib:test`（`handmade:test` と同じ形。`dir` を `src/Python/wiki-stdlib`、実行は `python3 -I -m unittest discover -s tests`。基準実装は標準ライブラリだけなので `uv run` は使わない）。
- 長すぎる `q` は、`wiki-handmade` では 500 にならなかった。直しは入れず、ならないことを示す試験を 1 件だけ足した。理由: 要求行の上限が 8192 で、LIKE のパターンの上限（SQLite の既定 50000 バイト）に届かない。
- `CLAUDE.md` は、作業記録 4 枚と突き合わせて食い違いだけ直した。契約の版（1.1.1）、`lab/`・4.4 の記述、`doc/research/` の行、語数 91 は、すでに実態どおりだった。

## やったこと

- `mise.toml`: `stdlib:test` を足し、`check` の `depends` と説明に入れた。
- `src/Python/wiki-handmade/tests/test_handmade.py`: `test_long_q_is_not_a_500`（`a` 600 字、`a` 8000 字、`あ` 900 字、`%` 600 字。`/api/terms?q=…` が 200 で `total` 0）。
- `log/work/_TEMPLATE.md`: 「セッション記録」の行を、`log/local/` に手元だけ、に。
- `doc/plan/chapters/02-glossary-ontology.md`: 分類の IRI の記述を、`<site>/glossary/#category-<id>` を指す（S021）に。
- `CLAUDE.md`: 2 章の `wiki-stdlib` に `tests/test_app.py`、3 章に `stdlib:test` と `handmade:test` の実際の実行（`-W error::ResourceWarning -m unittest discover -s tests`）、4 章に `base_alt` は README 13.3。

## 完了の定義の結果

実機（`127.0.0.1` の空きポートで `python3 -m handmade` を起動し、控えた PID だけで止めた）で `GET /api/terms?q=…`:

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `q` が `a` 600 字 | 実機 | 200（`total` 0） |
| `q` が `a` 501 字・`%` 600 字・`_` 4000 字 | 実機 | 200 |
| 要求行がちょうど上限（8192）、`q` が `a` 8000 字・8166 字 | 実機 | 200 |
| 要求行が上限を 1 字超える（`q` が `a` 8167 字） | 実機 | 414（500 ではない） |
| `GET /?q=<a 600 字>`（HTML） | 実機 | 200 |
| `mise run check` | | ○（終了コード 0。`stdlib:test` 6 件、`handmade:test` 147 → 148 件） |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- `wiki-handmade` の `q` の確認は、`a`・`%`・`_`・`あ` の繰り返しだけ。
