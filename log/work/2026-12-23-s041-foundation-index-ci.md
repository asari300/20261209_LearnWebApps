# S041 `foundation-index-ci`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s041-foundation-index-ci` |
| worktree | `.git-worktree/s041-foundation-index-ci` |
| 章と節 | 第 0 章 0.5 |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

0.5「サムネイル・メタ情報・CI」。2 週間前のプランをそのまま作らず、実態との差を埋める。差分から検査を決めるスクリプト、言語ごとのツールチェーンに備える設計、アクションの SHA 固定、解説。

## 決めたこと

| プランの案 | 判断 | 理由 |
| --- | --- | --- |
| `run.py thumb` | 作らない（足りている） | `shoot.py`（`portal:thumbs`）が 640×400 の PNG 3 枚を作り、コミット済み |
| `run.py index` | 作らない（要らない） | ポータルが `app.toml` を直接読んで検査する。レベルの到達は `check` が落ちるかで分かる |
| `ci_plan.py` | 作った（足りなかった） | 回す検査を選ぶ仕組みが無かった |
| 手動起動の CI | 足りていた | `ci.yml` は main への push と手動で `check` を回している |

- CI では絞らない。手元の全検査は 72〜146 秒で、うち `portal:check` が 62〜131 秒。公開リポジトリの標準ランナーは無料。PR が無いので、抜けた検査は main に残る。`ci.yml` は `ci_plan.py` を呼ばない。
- matrix は入れない。入れる目安は、Python と Node 以外の道具が要る最初の実装か、CI が 10 分超。得失は解説に書いた。
- `ci_plan.py` の引数は、比べる相手 1 つ（省略は `main`）。未コミットと未追跡のファイルも見る。
- ロックファイルは、実装ごとのものでも全部にする。

## やったこと

- `.github/scripts/ci_plan.py` と `test_ci_plan.py`（新設。試験 6 件）。`mise.toml` に `ci:plan` と、`check` への試験の追加。
- `.github/workflows/ci.yml`: `actions/checkout` を v7.0.1、`jdx/mise-action` を v5.6.2 の SHA で固定（どちらも軽量タグで、`v7`・`v5` と同じコミット。GitHub の API で 2026-12-23 に確認）。
- `content/chapters/00-foundation/0-5-thumb-meta-ci.md`（新設）。
- `doc/plan/chapters/00-foundation.md`（3.3 を足し、0.5 の古い行を直した）、`CLAUDE.md`。`spec/wiki/` は変えていない。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 検査一式 | `mise run check`（main の fecd606 までを取り込んだあと） | ○ 終了コード 0 |
| ci_plan の試験 | `python3 -I .github/scripts/test_ci_plan.py` | ○ 6 件、失敗 0 |
| `spec/wiki/` の変更で全部、`wiki-stdlib` だけでその実装の検査 | 同上 | ○ |
| サムネイルが 640×400 | `file src/Astro/portal/src/assets/thumbs/*.png` | ○ 3 枚（撮り直しはしていない） |
| 全 `app.toml` がポータルに載る | `portal:check`（89 件） | ○ 失敗 0 |
| Markdown | `md:lint` | ○ 0 件 |
| workflow の構文 | `actionlint` 1.7.12（手元の mise に入っていたもの）`.github/workflows/ci.yml` | ○ 終了コード 0（shellcheck は無い） |
| GitHub 上で CI が通る | main への push のあと | 【未確認】 |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- 契約の 13.1 に `app.toml` の `summary` は足していない（S027 の残り）。次の契約のセッションで扱う。
- 第 0 章の解説は 0.5 だけ。0.1〜0.4 は無い。
- 第 0 章のカード（目標 30 枚）と小演習は無い。
- 用語の候補 32 語のうち、原稿があるのは 8 語（slug の一致で数えた。分け方を変えて足した語は数えていない）。
- `doc/plan/README.md` の 7.2（`run.py thumb` に一本化）は古い。このセッションの範囲外。
- 7.2 の要望のうち、`app.toml` の鍵（`[check]`・`[ci]`・`[bench]`・`css`・`thumb_path`・全実装の検査から外す印）、起動済みの URL への契約テスト、アクセシビリティの要素は未対応。
- mise 本体の版は CI で固定していない（`mise-action` に `version` が無い）。
- GitHub の workflow の依存のロックファイル（`gh actions-lock`）は使っていない。
