# S002 `foundation-rules`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s002-foundation-rules` |
| worktree | `.git-worktree/s002-foundation-rules` |
| 章と節 | 第 0 章 0.1（規約とモノレポ）・0.2（版の固定）、最小の CI |

## 依頼

第 0 章の最初のセッション。`CLAUDE.md`、スキル 2 個、作業記録の雛形、雛形の整理、`mise.toml`・`mise.lock`・`.markdownlint-cli2.jsonc`、最小の CI を作る。契約（0.3 以降）、ポータル、セッション記録の仕組み、差分だけを検査する CI は範囲の外。

## 決めたこと

ユーザーが決めたこと（2026-12-10、[doc/plan/README.md](../../doc/plan/README.md) の 1.1・7.7）:

- CI は GitHub Actions を main への push で回す。PR は使わない。
- main へのマージと push は、確認なしで行ってよい（検収のあとに決まった。スーパーバイザーが `CLAUDE.md` と `finish-session` に反映した）。

既定のまま進めたこと:

- `finish-session` は feature ブランチへのコミットと報告までとし、マージと push はスーパーバイザーが行う付録に分けた。
- 取り込み済みの worktree とブランチの片付けは、ユーザーの確認を取ってから行う。

このセッションでの判断:

- `[tools]` は今回使う `uv`・`node`・`markdownlint-cli2` だけ。pnpm・hurl・`@redocly/cli`・`CARGO_BUILD_JOBS` は、使うセッションで足す。
- `uv` は 0.13.13、`node` は `26`（`mise.lock` で 26.15.0）、`markdownlint-cli2` は 0.24.2 に固定した。
- 根の `pyproject.toml` は依存なし。`playwright` は使う 0.5 で足す。`authors` は入れない（個人の名前をコミットしない）。
- セッション記録の仕組みは次のセッションで入れる。`CLAUDE.md` にもスキルにも書いていない。
- `.markdownlint-cli2.jsonc` は MD013 を外し、`gitignore: true` を足した（`.venv` や `node_modules` の中の Markdown を見ないため）。
- CI の書き方は GlobeMode の CI の workflow に合わせた（`actions/checkout@v7`、`jdx/mise-action@v5`、`MISE_AUTO_INSTALL: "false"`、`permissions: contents: read`）。`concurrency` と `schedule` と `pull_request` は入れていない（最小にするため）。
- 手元の mise のグローバル設定に `bun`・`pnpm` があり、`mise install --locked` が「lockfile に無い」で失敗する。`CLAUDE.md` の 3 章と `start-session` に、ツールを名前で指す回避を書いた。

## やったこと

- 作った: `CLAUDE.md`、`.claude/skills/start-session/SKILL.md`、`.claude/skills/finish-session/SKILL.md`、`log/work/_TEMPLATE.md`、この記録、`mise.toml`、`mise.lock`、`.mise/locks/npm-markdownlint-cli2/0.24.2/`（`mise.lock` が参照する）、`.markdownlint-cli2.jsonc`、`uv.lock`、`.github/workflows/ci.yml`
- 変えた: `pyproject.toml`（`learnwebapps-tools`、`[tool.uv] package = false`）、`README.md`（英語の要約）、`.gitignore`（`node_modules/`、`log/local/`、`mise.local.lock`）
- 消した: `src/20261209_learnwebappframework/`

## 完了の定義の結果

プランの 11（0.1・0.2・全節）の条件。確かめたのは 2026-12-10。

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `CLAUDE.md` とスキル 2 個がある | `ls`（`CLAUDE.md` は 85 行） | ○ |
| `src/20261209_learnwebappframework/` が無い | `ls src` が「No such file」 | ○ |
| `uv sync --locked` | 終了コード 0 | ○ |
| 新しい checkout で `mise trust && mise install --locked && mise run check` | 一時の worktree `tmp-s002-verify`（コミット済みの内容）で、下の注意つきで実行。`install` も `check` も終了コード 0 | ○（注意あり） |
| `mise.lock` と `uv.lock` がコミットされている | `git ls-files` に 2 つとも出る | ○ |
| `mise run md:lint` の警告 0 件（リポジトリ全体） | 34 ファイルで「0 issues」 | ○ |
| コミットした差分に、ホームのパス・メールアドレス・個人の名前・トークンが 0 件 | 「漏洩の検査」の形（ログイン名、git の名前とメール、`$HOME`、トークンの形）と、汎用の `/home/`・メールの形の両方で 0 件 | ○ |
| CI の workflow が読める | `act -l` でジョブ `check`（イベント push と workflow_dispatch）を確認。`actionlint 1.7.12` も 0 件 | ○ |
| CI の実際の実行 | 手元では実行できない | 【未確認】 |

- 注意: 手元の mise のグローバル設定（`bun`・`pnpm` など）があると、`mise install --locked` は「lockfile に無い」で失敗する（終了コード 1）。確かめるときは `MISE_CONFIG_DIR` と `MISE_GLOBAL_CONFIG_FILE` を空の設定に向けて、グローバル設定を外した。tmp の worktree でも、mise のツールの置き場（手元の共有）には既に 3 つが入っていたので、ダウンロードからの取得は再現していない。
- `mise.toml` の `uv`・`node`・`markdownlint-cli2` と GitHub Actions のアクションの版（`actions/checkout@v7`、`jdx/mise-action@v5`）の最新性は確かめていない。手本の GlobeMode が使っている指し方に合わせた。
- ステージした差分の漏洩検査: 0 件

## 残したこと

- 次のセッション: セッション記録の仕組み（第 0 章に足した 1 回）。契約 0.3 は `wiki-contract`。
