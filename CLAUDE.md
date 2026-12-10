# このリポジトリでの作業ルール

LearnWebApps は、Web アプリのフレームワークと周辺の分野を学ぶ教材のリポジトリ。方針と章ごとのプランは [doc/plan/README.md](doc/plan/README.md)（章のプランと食い違うときはこちらが優先）。

以下は**このリポジトリで作業するとき必ず守ること**。まだ無いものは「まだ無い」と書く。

## 役割

- メインエージェントはスーパーバイザー。方針決め、依頼文の作成、検収、ユーザーとの相談を受け持つ。
- 作業はサブエージェントが行う（指示が無ければ Sonnet/High）。
- S 番号（セッション番号）はスーパーバイザーが振る。

## 1. 作業は git worktree の feature ブランチで行う

`main` の作業ツリーを直接編集しない。1 セッション = 1 worktree = 1 つの節。手順は `/start-session` スキルにある。

- ブランチは `feature/sNNN-<topic>`、worktree は `.git-worktree/sNNN-<topic>`（`.gitignore` 済み）。`<topic>` は英小文字とハイフン。
- worktree を作ったら `mise trust && mise install --locked` と `uv sync --locked` を行う。
- **`.venv` を worktree 間で共有・symlink しない。**
- コミットは feature ブランチに行う。
- **CI は GitHub Actions を main への push で回す。PR は使わない**（2026-12-10 にユーザーが決めた）。
- **main へのマージと push は、検収を終えたスーパーバイザーが行う。ユーザーの確認は要らない**（2026-12-10 にユーザーが決めた）。サブエージェントは行わない。
- 取り込み済みの worktree とブランチの片付けは、ユーザーの確認を取ってから行う。
- main に未コミットの変更があったら、そこで止めてユーザーに伝える。勝手にコミットも stash もしない。

## 2. ディレクトリの意味

| 場所 | 意味 | 編集してよいか |
| --- | --- | --- |
| `doc/plan/` | 方針と章ごとのプラン（S001） | ○（計画を変えるときは同じコミットで直す） |
| `log/work/` | 作業記録（1 セッション 1 枚） | ○ |
| `log/local/` | ローカルだけのログ | ×（**コミットしない**） |
| `.claude/skills/` | スキル（`start-session`、`finish-session`） | ○ |
| `.github/workflows/` | CI | ○ |
| `.git-worktree/` | 作業用の worktree | ×（コミットしない） |
| `src/<言語>/…` | 実装（まだ無い） | ○ |
| `spec/wiki/` | 共通お題の契約（まだ無い。第 0 章の 0.3 で作る） | 第 0 章のセッションだけ |
| `content/` | 原稿（用語、章の解説、Anki。まだ無い） | ○ |

全体の配置の案は [doc/plan/README.md](doc/plan/README.md) の 2.3。できたものは、この表に足す。

## 3. ツールの分担

| 道具 | 受け持つもの | ロック |
| --- | --- | --- |
| mise | ツールの版（今は `uv`・`node`・`markdownlint-cli2`）とタスク | `mise.lock` |
| uv | Python 本体（`.python-version`）と Python の依存 | `uv.lock` |

- ツールは `mise.toml` に足し、`mise lock` で `mise.lock` を更新する。`.mise/locks/` も `mise.lock` が参照するのでコミットする。
- Python は mise に入れない。根の `pyproject.toml` は道具用の非パッケージ（依存は使うセッションで足す）。
- ロックファイルはすべてコミットする。
- タスクの名前は `<対象>:<動詞>`。今あるのは `check` と `md:lint`。
- 手元の mise のグローバル設定に別のツールがあると、`mise install --locked` が「lockfile に無い」と失敗することがある。そのときは `mise install --locked uv node npm:markdownlint-cli2` のように名前を指す。

## 4. 共通お題の契約

用語集 Wiki の契約（API・SQLite・画面・契約テスト）は `spec/wiki/` に置く予定で、**まだ無い**。作るまでの前提は [doc/plan/README.md](doc/plan/README.md) の 2.1・7.1 と [第 0 章のプラン](doc/plan/chapters/00-foundation.md) の 4 章。契約ができたら、この章にリンクと「契約を変えたら `info.version` を上げ、全実装の試験をやり直す」を書く。

## 5. 教材の書き方

- 文書は日本語。README は英語の要約を付ける。
- 版・日付・仕様の状態は一次情報（公式の文書、レジストリ）か手元の実行で確かめる。出典 URL と確認日を付ける。確かめられなかったものには【未確認】と書く。推測を事実のように書かない。
- Markdown は markdownlint の警告を出さない（行の長さ MD013 だけ外してある）。見出し・リスト・表・コードブロックの前後は空行にする。
- 原稿の置き場、カードの記法、用語の書き方は、まだ無い。決まるまでは [doc/plan/README.md](doc/plan/README.md) の 2.2・5.1・7.3 に従う。

## 6. エージェントがしないこと

次は、手順書を書くだけにして、ユーザーが行う。

- クラウド（Cloudflare など）の実環境の操作（アカウント、ログイン、デプロイ、DNS）
- sudo が要る導入
- Windows 側の操作（Hyper-V、VirtualBox、`wslc.exe`）
- 実機が要る作業
- 課金を伴う操作

権限で拒まれた操作を、別の方法で通そうとしない。何を拒まれたかを報告する。

## 7. 締めのチェックリスト

`/finish-session` の手順に従う。**どれかが落ちたらそこで止めて報告する。**

1. `mise run check` が通る
2. 作業記録を数字で仕上げる
3. ステージした差分に、ホームのパス・メールアドレス・個人の名前・トークンが 0 件
4. feature ブランチにコミットする
5. main へのマージと push は、検収のあとにスーパーバイザーが行う（ユーザーの確認は要らない）
