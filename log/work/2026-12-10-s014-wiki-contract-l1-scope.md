# S014 `wiki-contract-l1-scope`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s014-wiki-contract-l1-scope` |
| worktree | `.git-worktree/s014-wiki-contract-l1-scope` |
| 章と節 | 第 0 章（契約の直し）。第 4 章 4.2 の実装と解説を合わせる |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

契約テストの L1（読む）が、L2（書く）の要素（`#new-link`・`#edit-link`・`#delete-form` と CSRF のトークン）を要求している不具合を直す。`wiki-handmade` が偽の CSRF トークン（`unused-in-l1`）つきの削除フォームを出して L1 を通していた。あわせて、S007 の申し送りだった `#fw-name`（全ページ必須）の試験の穴を埋める。

## 決めたこと

- 書き込みにかかわる 4 つの要素は L2 のもの。L0・L1 の実装は出さなくてよい（出してもよいが、L0・L1 の試験は見ない。飛び先が動くことは約束しない）。契約の README の 1・3・8 を直した。
- **契約の版は 1.0.1 → 1.1.0（副）**。12 の規則に当てはめると、主は「通っていた実装が落ちる変更」で、今回は要求をゆるめるので落ちる実装は無く、当たらない。修正は「動きを変えない文面の直し」で、L0・L1 の実装が出さなくてよい要素が変わる（契約の動きが変わる）ので当たらない。残るのは、後方互換の変更の副。12 の表に「要求をゆるめる変更（通っていた実装は落ちない）」を副の例として足した。【規則の例に無い種類なので、スーパーバイザーの見立てと同じ結論だが、表の文面を足して決めた】
- L2 で見る場所: `l2_write.hurl` の「書き込みの入口」の節に、`/` と `/terms` の `#new-link`、詳細の `#edit-link` と削除フォーム（`method`・`action`・CSRF の隠し入力 1 個）を置いた。削除フォームの隠し入力の存在は、これまで L1 でだけ数えていて、L2 は `string()` で取り出すだけ（無ければ空文字で 403 になるだけ）だったので、`count` で明示した。
- `#fw-name` の穴: 新規のフォーム（`l2_write`）と作成の 422 の再表示（`l2_errors`）は元から見ていた。足したのは、編集のフォーム（`l2_write`）と更新の 422 の再表示（`l2_errors`）。これ以外の検査は足していない。

## やったこと

- 契約: `spec/wiki/README.md`（版、L0 の行、1 の注記、8 の表、12 の表と履歴、英語の要約）、`openapi.yaml`（`info.version`、`Health` の例と `const`）、`tests/l0_health.hurl`（期待値）、`tests/l1_read.hurl`（314・378〜380 行目を削除）、`tests/l2_write.hurl`・`tests/l2_errors.hurl`（上の追加）。
- 版の文字列: `schema.sql`・`seed.schema.json` のコメント、基準実装と `wiki-handmade` の `CONTRACT` とコメント、`wiki-handmade` の単体試験の期待値、`CLAUDE.md`、`doc/plan/chapters/00-foundation.md`・`12-rails-phoenix.md` の `/healthz` の例、`4-2-mini-framework.md`。
- `src/Python/wiki-handmade/handmade/app.py`: `#new-link`（`/`・一覧）、`#edit-link`、偽の削除フォーム、`shortcut:` のコメント、使わなくなった `href` を外した。単体試験 `test_no_write_elements_in_l1` を足した（`/`・`/terms`・詳細に 4 語が無い）。
- `content/chapters/04-web-protocols/4-2-mini-framework.md`: 「手を抜いた所」の表から削除フォームの行を消し、冒頭に書き込みの入口を出さない理由を 1 文足した。
- 変えていない: 契約の動き（URL・状態コード・検証）、基準実装の動き（版の文字列だけ）、`.claude/`、既存の観察の記録 `transcripts/07-router-negotiation.txt`（実行した時点の出力で、`"contract": "1.0.1"` が残る）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 基準実装が L2 まで | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run wiki:test src/Python/wiki-stdlib` | ○ 終了コード 0、`reached L2 (target L2)` |
| `wiki-handmade` が L1 まで | `… mise run wiki:test src/Python/wiki-handmade` | ○ 終了コード 0、`reached L1 (target L1)`（L1 は 46 要求のまま） |
| `wiki-handmade` に書き込みの要素が無い | 単体試験 `test_no_write_elements_in_l1`、`grep` | ○ `app.py` に `delete-form`・`data-csrf`・`edit-link`・`new-link` が 0 件。`mise run handmade:test` は 80 件 OK |
| 検査が L2 に移って効いている | 基準実装の写し（作業用の一時の場所）で `id` を壊して `wiki:test` | ○ 下の表 |
| `run.py selftest` | `python3 -I spec/wiki/run.py selftest` | ○ 69 件の期待値がモデルと一致 |
| `mise run check` | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run check` | ○ 終了コード 0 |
| 前の版が残っていない | `git grep "1\.0\.1"` | ○ 残りは意図したもの（12 の表と履歴、`02-glossary-ontology.md` の「契約 1.0.1 で採られた」、`transcripts/07-…`、無関係の `1.0.1`） |

| 写しでの変更 | L0 | L1 | L2 |
| --- | --- | --- | --- |
| 削除フォームの `id` を `delete-formx` にする | 通る | 通る | 落ちる（`l2_write.hurl` 285 行目） |
| `edit-link` を壊す | 通る | 通る | 落ちる（同 284 行目） |
| `new-link` を壊す | 通る | 通る | 落ちる（同 274 行目） |

- ステージした差分の漏洩検査: 0 件（コミットの前に実行）

## 残したこと

- `#fw-name` を足した 2 か所（編集のフォーム、更新の 422）を落として確かめる写しは作っていない【未確認】。基準実装で通ることだけ確かめた。
- `transcripts/07-router-negotiation.txt` の `"contract": "1.0.1"` は、観察の記録なので直していない（次に撮り直すとき 1.1.0 になる）。
- 404・403 などのエラーページの `#fw-name` は、依頼の範囲外なので足していない。
