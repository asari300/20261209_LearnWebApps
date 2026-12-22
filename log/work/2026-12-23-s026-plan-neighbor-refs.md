# S026 `plan-neighbor-refs`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s026-plan-neighbor-refs` |
| worktree | `.git-worktree/s026-plan-neighbor-refs` |
| 章と節 | なし（公開の文書の直し） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

公開の文書にある、手元の隣のリポジトリのフォルダ名と、非公開の側（exam）の中の道を、役割の書き方に直す。`src/`・`spec/`・`content/`・`mise.toml` は触らない。過去のコミットは書き換えない。

## 決めたこと

- `GlobeMode` と `exam` の呼び名は残す。`GlobeMode` の中の道・ファイル名・記録の番号は役割の説明にした。
- 第 3 章のプランは、git 依存（`rev` 固定）から 2026-12-16 の決定（手元の隣のフォルダ、CI では回さない、中身を写さない）に合わせた。2 ファイルを写す予備案は、この決定と食い違うので消した。
- フォルダの場所の渡し方は「コミットしない手元の設定」までを書き、結び方は第 3 章の最初のセッションに残した（既定のまま進めた判断）。
- 出力の名前（`dist/anki/` の TSV と報告、`content/cards/_verify/`）は、このリポジトリで作る物なので残した。

## やったこと

14 ファイル、56 回の置き換え（節ごとの書き直しも 1 回と数える）。

| ファイル | 回数 |
| --- | --- |
| `doc/plan/chapters/03-anki.md` | 23 |
| `doc/plan/README.md` | 8 |
| `doc/plan/chapters/08-python.md` | 5 |
| `doc/plan/chapters/00-foundation.md`、`25-webgpu-threejs.md` | 各 3 |
| `doc/plan/chapters/01-astro-portal.md`、`09-rust.md`、`12-rails-phoenix.md`、`17-testing-cicd.md`、`26-observability-benchmark.md` | 各 2 |
| `doc/plan/chapters/02-glossary-ontology.md`、`15-ui-ux.md`、`22-hardware.md`、`log/work/2026-12-10-s002-foundation-rules.md` | 各 1 |

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 直す前の検索 | `git grep -n -i`（呼び名、日付つきの名前、隣への道） | 21 ファイル、101 行 |
| 直した後の同じ検索（この記録を除く） | 同上 | 21 ファイル、75 行。呼び名、教材自身の名前（`exam_hint`、用語の `monorepo`、消した雛形）、範囲外の 2 行 |
| 隣のリポジトリのフォルダ名がある行 | 同上 | 6 行のうち 5 行を直した。残り 1 行は範囲外（`.claude/hooks/`） |
| このリポジトリ自身の消した雛形の名前（日付つきの形） | 同上 | 4 行を残した（隣ではない） |
| `src/`・`spec/`・`content/`・`mise.toml` の該当 | 同上 | 0 件 |
| `mise run check` | 終了コード | 0 |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- `.claude/hooks/save_session_log.py` の説明文に隣のフォルダ名が 1 行ある（今回の範囲外）。`test_save_session_log.py` の説明文には呼び名と手本の記録の番号が 1 行ある。
- 過去のコミットには直す前の文が残る（履歴は書き換えない）。該当の語を足し引きしたコミットは、直す前の HEAD までで 3 個（`git log -G`）。
