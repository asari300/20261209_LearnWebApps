---
name: start-session
description: LearnWebApps で新しいセッション（作業）を始める。worktree に feature ブランチを切り、mise と uv を整え、作業記録の下書きを作る。「作業を始める」「worktree を切って」と言われたとき、またはこのリポジトリで実装・修正・文書作成を始める前に使う。
---

# セッションの開始

このリポジトリでは **`main` の作業ツリーを直接編集しない**。理由は [CLAUDE.md](../../../CLAUDE.md) の 1 章。

## 1. S 番号と topic を決める

- S 番号はスーパーバイザーが振る。依頼文に書いてある番号を使う。無ければ、スーパーバイザーに聞く（自分で決めない）。
- topic は英小文字とハイフンの短い名前（例 `foundation-rules`）。章と節は [doc/plan/chapters/](../../../doc/plan/chapters/) のプランで確かめる。
- ブランチは `feature/sNNN-<topic>`、worktree は `.git-worktree/sNNN-<topic>`。

## 2. worktree を作る

依頼文が worktree を用意済みなら、この節は飛ばして 3 へ進む。

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
TOPIC=sNNN-<topic>
WT="$MAIN/.git-worktree/$TOPIC"

cd "$MAIN"
git worktree list                      # 同名が無いか確認
git status --porcelain                 # main 側に未コミットの変更が無いか確認
git worktree add -b "feature/$TOPIC" "$WT" main
```

- `main` に未コミットの変更があったら、**そこで止めてユーザーに伝える**。勝手にコミットも stash もしない。

## 3. ツールを整える

```bash
cd "$WT"
mise trust && mise install --locked
uv sync --locked
```

- `mise install --locked` が「lockfile に無い」と失敗するときは、手元のグローバル設定のツールが原因のことがある。`mise install --locked uv node pnpm hurl npm:markdownlint-cli2 npm:@redocly/cli` のように、このリポジトリのツールを名前で指す（[CLAUDE.md](../../../CLAUDE.md) の 3 章）。
- `.venv` を main からコピー・symlink しない。

## 4. 作業記録の下書きを作る

`log/work/<YYYY-MM-DD>-sNNN-<topic>.md` を [log/work/_TEMPLATE.md](../../../log/work/_TEMPLATE.md) から作る。

- この時点では「日付 / ブランチ / worktree / 章と節 / 依頼」まで埋める。
- 残りは作業しながら書き足す。

## 5. 以降は worktree の中で作業する

- すべてのコマンドとファイル編集を `$WT` 側で行う。
- 最初のファイル操作のときに、`$MAIN` のパスを使っていないか一度確かめる。
- シェルのカレントディレクトリが main に戻る環境では、**絶対パスで `$WT` を指す**。

## 終わったら

`/finish-session` を使う。
