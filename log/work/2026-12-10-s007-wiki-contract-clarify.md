# S007 `wiki-contract-clarify`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s007-wiki-contract-clarify` |
| worktree | `.git-worktree/s007-wiki-contract-clarify` |
| 章と節 | 第 0 章 0.3（契約）の文面の確定 |
| セッション記録 | スーパーバイザーが保存したら書く |

## 依頼

2 つ目の実装を作る前に、契約（`spec/wiki/README.md`、1.0.0）の曖昧な所を文書で確定する。今の契約テストと基準実装の動きを正とし、動きは変えない。版は 1.0.1。

## 決めたこと

- 動きは変えず文面だけ直すので、版は修正（1.0.1、README の 12）。
- 「空白だけ」は、ASCII の空白を必ず含み、それ以外の Unicode の空白は実装の言語の標準の trim に任せる。試験が見るのは半角の空白だけ。基準実装（Python の `str.strip()`）の動きは変えない。
- 契約テストの検査の中身は、版の値（`l0_health.hurl` の `contract`）のほかは変えていない。

## やったこと

- `spec/wiki/README.md`: 次を確定して書いた。
  - `/`（L0）と一覧（L1）の必須要素を表で分けた
  - 「空白だけ」の範囲
  - 任意の項目（`aliases`・`relations` とその鍵）の `null` は省略と同じ
  - PUT と HTML の更新は全置換（省けば空）
  - 成功の `Location` は相対でも絶対でもよい
  - `#total` は件数の数字を含めばよい
  - 編集フォームの `aliases` と関係の初期値の書式（試験は `contains` だけ）
  - 検証失敗で出し直すフォームは、送られた文字列をそのまま戻す
  - CSRF のトークンは、1 度取れば別のフォームの POST にも何度でも使える
  - 応答の項目の数（用語 8、`relations` 8 鍵、`items` 6、`/healthz` 3）
  - `#term-ja`・`#term-definition` の中身に空白を足さない
  - 12 に履歴を追加
- 版を 1.0.1 に揃えた: `openapi.yaml`（`info.version`、`Health` の例、`contract` の `const`）、README（見出しと本文、英語の要約）、`app.py`（`CONTRACT`）、`l0_health.hurl`、`schema.sql`（正と写し）・`seed.schema.json` のコメント、`CLAUDE.md`、章プラン 00・12 の `/healthz` の例。
- `spec/wiki/tools/check_spec.py`: `src/*/*/` の下の `schema.sql`・`wiki.css` が正と同じ内容かを確かめる（写しを 1 バイト変えて `NG` が出ることを手で確かめた）。README の 11 にも書いた。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 版が揃い、`1.0.0` が契約と基準実装に残らない | `git grep "1\.0\.0" -- spec src/Python CLAUDE.md doc`（残りは README の履歴行、章プラン 00 の「1.0.0 から始める」、無関係の npm の版） | ○ |
| `mise run check` | `LD_LIBRARY_PATH` を付けて実行。終了コード 0（`wiki-stdlib: reached L2`） | ○ |
| 契約テストの検査の中身を変えていない | 変えたのは `l0_health.hurl` の `contract` の期待値だけ | ○ |
| ステージした差分の漏洩検査 | 下の記録 | 0 件 |

## 残したこと

- `/` の `#new-link` は README で必須にしたが、`l0_health.hurl` は検査していない（一覧の `l1_read.hurl` だけが見る）。基準実装は出している。検査を足すかは別の判断。
- `#fw-name` を全ページで見る試験は L0・L1・L2 の一部だけ（README の 8 は「全ページ」）。
- 全角の空白だけの値の扱いは、実装によって違ってよい（試験が見ない）。
