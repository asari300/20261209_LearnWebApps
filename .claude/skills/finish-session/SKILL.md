---
name: finish-session
description: LearnWebApps のセッションを締める。検査、作業記録の仕上げ、漏洩の検査、feature ブランチへのコミット、報告までを順に行う。「作業を終わる」「まとめて」「コミットして」と言われたとき、または一区切りついたときに使う。main へのマージと push は、末尾の付録の手順で、検収を終えたスーパーバイザーが行う（サブエージェントは行わない）。
---

# セッションの締め

順番に通す。**どれかが落ちたら、そこで止めて報告する。** 検査を通さずにコミットしない。

以下はすべて worktree で実行する。

## 1. 検査

```bash
mise run check
```

- 終了コードが 0 であること。`check` の中身は `mise.toml` にある（今は `md:lint`、`uv sync --locked`、記録フックの試験、`log/sessions/` があるときの伏せ字の検査）。
- 作った実装や契約があれば、そのプランの「完了の定義」の条件も 1 つずつ実行して確かめる。

## 2. 作業記録を仕上げる

`log/work/<日付>-sNNN-<topic>.md` の「決めたこと / やったこと / 完了の定義の結果 / 残したこと」を埋める。

- 結果は**数字で**書く。通っていない項目は「通っていない」、確かめていないものは【未確認】と書く。
- 計画を変えたなら、[doc/plan/](../../../doc/plan/) を同じコミットで直す。

## 3. 漏洩を検査する

```bash
git add -A
git status --porcelain                                     # 意図していない差分が無いか読む
LEAK="$(whoami)|$(git config user.name)|$(git config user.email)|$HOME|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}"
git diff --cached -U0 | grep '^+' | grep -nE "$LEAK" \
  && echo "漏洩の疑いあり。止める" || echo "漏洩の疑い 0 件"
```

- 見るのは、手元のログイン名、git の名前とメールアドレス、ホームのパス、長さまで指定したトークンの形。
- 何か出たら、意図した記述かを 1 件ずつ確かめる。疑わしければ止める。直してから、もう一度 `git add -A` と検査をやり直す。

## 4. feature ブランチにコミットする

```bash
git commit
```

- **feature ブランチにコミットする。`main` へ直接コミットしない。**
- 件名は `S<NNN>: <何をしたか>`。本文は「何を・なぜ」。末尾に、システムが指示する Co-Authored-By の行を付ける。

## 5. 報告する

スーパーバイザーに次を伝える。

- 作ったファイルと消したファイル
- 検査の結果（実行したコマンドと終了コード）
- ブランチ名とコミット
- 変えた点とその理由
- 確かめていないこと、【未確認】のもの
- ユーザーに決めてほしいこと（あれば）

**ここまでで、サブエージェントの仕事は終わり。main へのマージと push はしない。**

---

## 付録: main への取り込みと push（検収を終えたスーパーバイザーが行う）

CI は main への push で回す（PR は使わない）。ユーザーの確認は要らない（2026-12-10 にユーザーが決めた）。**検収が済み、1 の検査が通っていること**が条件。

### マージの前: セッション記録を保存してコミットする

記録の保存は、サブエージェントの会話が終わってからでないとできない。検収のあと、マージの前に、feature ブランチの worktree で次を行う（フックは main の `log/local/` に書くので、保存し直してから写す）。

```bash
MAIN=$(git worktree list --porcelain | awk '/^worktree /{print $2; exit}')
BRANCH=feature/sNNN-<topic>
cd "$MAIN/.git-worktree/${BRANCH#feature/}"

# 1. 保存し直す（最後の行に、本体の記録のパスが出る）
MD=$(CLAUDE_PROJECT_DIR="$MAIN" python3 .claude/hooks/save_session_log.py --latest --match "$BRANCH" --out "$MAIN/log/local" | tail -n 1)

# 2. 本体の記録と、まだ log/sessions/ に無いサブエージェントの記録を写す（サブエージェントの記録は「本体の記録の名前 + -agent-<id>.md」）
mkdir -p log/sessions
cp "$MD" log/sessions/
for f in "${MD%.md}"-agent-*.md; do
  [ -e "$f" ] && { [ -e "log/sessions/$(basename "$f")" ] || cp "$f" log/sessions/; }
done

# 3. 伏せ字の取りこぼしが 0 件か（CLAUDE_PROJECT_DIR を付けて、手元の追加の語 redact-terms.txt も見る）
CLAUDE_PROJECT_DIR="$MAIN" python3 .claude/hooks/save_session_log.py --check log/sessions/*.md

# 4. 3 の漏洩検査を、ステージした差分にかけ直してから、feature ブランチにコミットする
git add -A
git diff --cached -U0 | grep '^+' | grep -nE "$LEAK" \
  && echo "漏洩の疑いあり。止める" || echo "漏洩の疑い 0 件"
git commit -m "S<NNN>: セッション記録を保存" -m "<Co-Authored-By の行>"
```

- `--check` が 1 件でも出たら、コミットしない。スクリプトの規則か `redact-terms.txt` を直し、1 からやり直す。記録を手で直さない。`--check` の表示はローカルの名前と追加の語の中身を出さない。
- `LEAK` は 3 の定義。別のシェルなら、3 の 1 行を再度実行する。
- 写すのは `log/local/` の整形版（`*.md`）だけ。`log/local/raw/` の生ログは絶対にコミットしない（`git status` に出たら止める）。
- 2 で、すでに `log/sessions/` にある本体の記録は上書きする（同じセッションの新しい写し）。サブエージェントの記録は、すでにあれば写さない（終わった会話は変わらない）。
- この記録は保存した時点までの写し。これ以降のやり取りは、次のセッションの保存で入る。
- 同じセッションの記録を別のブランチが先にマージしていて、マージで衝突したら、新しい写し（この feature ブランチ側）を採る。

コミットしたら、次のマージに進む。

```bash
git -C "$MAIN" status --porcelain        # 未コミットの変更が無いか。あれば止めて伝える
git -C "$MAIN" merge --no-ff -m "Merge $BRANCH: <要約>" "$BRANCH"
```

push の前に、3 の漏洩検査を **main と origin/main の差分**にもかける。0 件であることを確かめてから push する。

```bash
git -C "$MAIN" diff origin/main..main -U0 | grep '^+' | grep -nE "$LEAK" \
  && echo "漏洩の疑いあり。push しない" || echo "漏洩の疑い 0 件"
git -C "$MAIN" push origin main
```

- 3 の `LEAK` は、同じシェルで定義したものを使う。別のシェルなら、3 の 1 行を再度実行する。
- feature ブランチは push しない。
- push のあと、Actions の結果を確かめる。落ちたら、新しいセッション（worktree）で直す。
- 取り込み済みで未コミットの変更が無い古い worktree は、ユーザーの確認を得てから `git worktree remove` と `git branch -d` で消す（`-D` と `--force` は使わない）。
