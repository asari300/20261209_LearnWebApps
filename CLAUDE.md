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
- 取り込んで push したら、その worktree とブランチをスーパーバイザーが片づける（`git worktree remove` と `git branch -d`。`--force` と `-D` は使わない。未コミットの変更が残っていたら止めて伝える）。ユーザーの確認は要らない（2026-12-16 にユーザーが決めた）。
- main に未コミットの変更があったら、そこで止めてユーザーに伝える。勝手にコミットも stash もしない。

## 2. ディレクトリの意味

| 場所 | 意味 | 編集してよいか |
| --- | --- | --- |
| `doc/plan/` | 方針と章ごとのプラン（S001） | ○（計画を変えるときは同じコミットで直す） |
| `doc/research/` | 調べものと見直しの記録（一覧は下の「調べものの記録」） | ○ |
| `log/work/` | 作業記録（1 セッション 1 枚） | ○ |
| `log/sessions/` | 使わない（セッション記録は push しない。7 章）。`.gitignore` 済み | ×（**コミットしない**） |
| `log/local/` | ローカルだけのログ（フックが書く整形版と生ログ `raw/`、`redact-terms.txt`） | ×（**コミットしない**） |
| `.claude/skills/` | スキル（`start-session`、`finish-session`） | ○ |
| `.claude/hooks/` | セッション記録を保存するフックとその試験 | ○（伏せ字の規則は弱めない） |
| `.github/workflows/` | CI | ○ |
| `.git-worktree/` | 作業用の worktree | ×（コミットしない） |
| `src/<言語>/…` | 実装（一覧は下の「実装の一覧」）。各実装は `app.toml` を置く（契約の 13） | ○ |
| `spec/wiki/` | 共通お題の契約（OpenAPI、SQLite のスキーマ、試験データ、契約テスト `tests/*.hurl`、実行器 `run.py`）。`seed.json` は用語集の全語で、ポータルのビルドの出力の写し（手で直さない。原稿を直したら `mise run glossary:seed` で作り直す。ずれると `portal:check` が落ちる） | 第 0 章のセッションだけ（L3〜L5 の章は、自分のレベルの分を足す） |
| `content/glossary/` | 用語の原稿（`<slug>.md`）と分類 `categories.json`。書き方は [content/glossary/README.md](content/glossary/README.md)。検査は `src/Astro/portal/src/glossary/`（ビルドで落ちる）。今の語数は下の「用語の内訳」の和。画面は `/glossary/`（索引）と `/glossary/<slug>/`（詳細。S011。URL は `/glossary/` に揃えた。README 7.4） | ○ |
| `content/chapters/` | 章の解説の下書き（フォルダは下の「章のフォルダ」）。各 `.md` は frontmatter `chapter`・`section`・`name`・`state`（任意で `apps`・`terms`）が要る。無いとポータルのビルドが落ちる。Anki の原稿は次の行の `content/cards/` | ○ |
| `content/cards/` | Anki の原稿（`<NN-slug>/cloze.yaml`・`select.yaml`、凍結した設定 `deck.yaml`、取り込み手順 `IMPORT.md`、ID の台帳 `_verify/ids.txt`）。書き方は [content/cards/README.md](content/cards/README.md)。枚数は下の「カードの内訳」。再解答と裁定は `_verify/<NN-slug>.yaml` | ○ |
| `dist/anki/` | `mise run cards:build` の出力（TSV、枚数、報告はコミットする。`.apkg` はしない）。CI では作れないので、原稿を直したら作り直してコミットする | 手で直さない |
| `.github/scripts/` | CI まわりのスクリプト。`ci_plan.py`（差分から回す検査を決める）とその試験。`check` にタスクや実装を足したら `RULES` も直す（忘れると試験が落ちる） | ○ |

全体の配置の案は [doc/plan/README.md](doc/plan/README.md) の 2.3。できたものは、この表に足す。

実装・タスク・章・用語の内訳を足すときは、該当の一覧の**末尾に 1 行足す**。既存の行は、その項目が変わったときだけ直す。

### 実装の一覧

- `src/Python/wiki-stdlib/`（契約の基準実装。`tests/test_app.py` は契約テストで見ない端の入力の単体試験）
- `src/Astro/portal/`（ポータル。`kind = "static"`）
  - content collections は `glossary`・`chapters`・`showcase`（各実装の `app.toml`）の 3 つで、章と `app.toml` の検査と集計は `src/catalog/`
  - トップは実装のギャラリー
  - 章の解説は `/chapters/`（URL と原稿の相対リンクの扱いは `src/chapters/pages.ts`）
  - 検索は `/search/`（索引は `pnpm build` の後ろで pagefind が作る）
  - サムネイル `src/assets/thumbs/<id>.png` はコミットし、`mise run portal:thumbs` で撮り直す
  - 島は `src/islands/`（絞り込みは Svelte、起動コマンドの複写は React。島が無くても全部読める形にする）。比較のページは `/lab/directives/`
- `src/Python/wiki-handmade/`（第 4 章の学習用。`app.toml` は `level = "L1"`。標準ライブラリだけ・`dependencies = []`）
  - 4.1 の `steps/`
  - 4.2 のミニフレームワーク `handmade/`
  - 4.3 の CORS・Cookie（`cors`・`cookie.py`・観察用の `/lab/…`。契約に無い環境変数 `HANDMADE_CORS_ORIGINS`・`HANDMADE_CORS_CREDENTIALS`）
  - 4.4 の TLS（契約に無い環境変数 `HANDMADE_TLS_CERT`・`HANDMADE_TLS_KEY`。両方あるときだけ。証明書は `log/local/certs/` に作りコミットしない）と `lab/`（`dns_query.py`・`dns_fake.py`・`proxy.py`）
- `src/Python/proto-lab-h2h3/`（第 4 章 4.5 の観察用。Hypercorn で h1・h2・h3。独立した uv のプロジェクト。用語集 Wiki の実装ではないので `app.toml` は置かない）
- `src/Python/anki-cards/`（原稿を検査して Anki のデッキにする `webcards`。独立した uv のプロジェクト。生成は非公開の別リポジトリのエンジンを、環境変数 `LWA_EXAM_DIR` で読み込む。**エンジンの場所と中身は、このリポジトリのファイルに書かない**）
- `src/Python/glossary-tools/`（`sparql.py` は `terms.jsonld` に手元で SPARQL を投げる CLI で、例は `queries/`。`tests/` は候補の表の整合も見る。依存は根の `pyproject.toml` のグループ `sparql`。`app.toml` は置かない）

### 用語の内訳

- S009 で 63 語
- S012 で第 4 章 4.1 の 7 語
- S013 で 4.2 の 7 語
- S015 で 4.3 の 7 語
- S017 で 4.4 の 7 語
- S024 で 4.5 の 7 語
- S031 で `udp` の 1 語
- S033 で第 3 章の 8 語
- S037 で第 2 章の 7 語

### 章のフォルダ

- `01-astro-portal/`
- `02-glossary-ontology/`
- `03-anki/`
- `04-web-protocols/`（`transcripts/` は観察の出力で、先頭に道具の版と日付を付ける）

### カードの内訳

- 第 3 章の 20 枚
- 第 4 章の 60 枚（S032 の見本 5 枚を含む）

### 調べものの記録

- `glossary-review-2026-12-10.md`（用語の見直し）
- `glossary-review-2026-12-23.md`（用語の見直し。第 4 章で足した 35 語）
- `web-proto-source-check-2026-12-17.md`（第 4 章の【未確認】と RFC の引用を原文で確かめた記録）
- `web-proto-source-check-2026-12-23.md`（第 4 章の【未確認】と RFC の引用を原文で確かめた記録。4.5）
- `glossary-candidates.tsv`（各章プランの用語の候補を統合した表。S037。語を書く前に slug を引く）
- `glossary-category-review-2026-12-23.md`（分類 11 個に収まらない語の数と案。未決定）
- `glossary-review-2026-12-23b.md`（用語の見直し。第 2・3 章で足した 15 語と `udp`。S039）

## 3. ツールの分担

| 道具 | 受け持つもの | ロック |
| --- | --- | --- |
| mise | ツールの版（今は `uv`・`node`・`pnpm`・`hurl`・`markdownlint-cli2`・`@redocly/cli`）とタスク | `mise.lock` |
| uv | Python 本体（`.python-version`）と Python の依存 | `uv.lock`（`proto-lab-h2h3` は自分の `uv.lock`） |
| pnpm | ポータル（`src/Astro/portal/`）の npm の依存（pnpm 本体の版は mise） | `src/Astro/portal/pnpm-lock.yaml` |

- ツールは `mise.toml` に足し、`mise lock` で `mise.lock` を更新する。`.mise/locks/` も `mise.lock` が参照するのでコミットする。
- Python は mise に入れない。根の `pyproject.toml` は道具用の非パッケージ（依存は使うセッションで足す。`uv sync --locked` は `thumbs` を入れない）。今の依存は次のとおり。
  - `spec:check` が使う `jsonschema` と `pyyaml`
  - サムネイル撮影だけが使うグループ `thumbs` の `playwright`
  - SPARQL の道具だけが使うグループ `sparql` の `pyoxigraph`
- ロックファイルはすべてコミットする。
- ポータルの `astro dev`・`astro build` が使う利用状況の送信は、根の `mise.toml` の `[env]`（`ASTRO_TELEMETRY_DISABLED=1`）で止めている。mise の外で動かすときは自分で付ける。
- タスクの名前は `<対象>:<動詞>`。今あるのは次の表のとおり。

| タスク | すること | `check` に入るか |
| --- | --- | --- |
| `check` | この表で「○」のタスクと、`uv sync --locked`、記録フックの試験、`ci_plan.py` の試験 | — |
| `md:lint` | Markdown の lint（markdownlint-cli2） | ○ |
| `spec:lint` | `spec/wiki/openapi.yaml` の lint | ○ |
| `spec:check` | `spec/wiki/` の試験データと SQL の整合 | ○ |
| `wiki:test <dir>` | 実装の契約テスト。`<dir>` の `app.toml` を読み、起動して L0 から狙うレベル（`app.toml` の `level`）までの Hurl を当てる | ○（基準実装と `wiki-handmade`） |
| `wiki:selftest` | 契約テストの期待値を Python のモデルと照合する | ○ |
| `portal:check` | ポータルの `pnpm install --frozen-lockfile`・`astro check`・`astro build`・`dist/` の試験。`spec/wiki/seed.json` が今の原稿からの出力と一致すること、用語集の全語の画面・内部リンクの切れ 0 件、章の frontmatter と `app.toml` の検査、章の全節の画面と検索の索引の件数も見る | ○ |
| `wiki:seedtest <dir>` | 実装を `seed.json` で起動して `total` を確かめる | ○（基準実装に対して行う） |
| `glossary:seed` | 原稿から `spec/wiki/seed.json` を作り直す | × |
| `cards:check` | カードの原稿の検査 W200〜W206。`dist/anki/counts.json` が原稿の枚数と違えば落ちる。生成エンジンは要らない | ○ |
| `cards:test` | `webcards` の試験。生成の試験は `LWA_EXAM_DIR` があるときだけ | ○ |
| `cards:build` | `dist/anki/` を作る。`LWA_EXAM_DIR` が要る。`check` には入れない | × |
| `portal:thumbs` | 各実装のトップを headless の Chromium で撮る。`check` と CI には入れない。初回は `uv run --group thumbs playwright install chromium` | × |
| `stdlib:test` | `src/Python/wiki-stdlib/tests/` の単体試験。`Content-Length`・タイムアウト・桁あふれ・深い入れ子・孤立サロゲート・長すぎる `q`。`python3 -I -m unittest discover -s tests` | ○ |
| `h2h3:test` | `src/Python/proto-lab-h2h3/` の試験。Hypercorn を `127.0.0.1` で起こし h1・h2・h2c・h3 を Python の客で見る。`openssl` が無ければ飛ばす | ○ |
| `handmade:test` | `src/Python/wiki-handmade/` の試験。`uv run --locked python -I -W error::ResourceWarning -m unittest discover -s tests`。4.1 の解析・chunked・keep-alive と各段の起動、4.2 の `handmade/`（ルータ、ミドルウェア、ETag・304、gzip、エスケープ、LIKE のエスケープ、起動）、4.3 の CORS・Cookie（`tests/test_origin.py`）、4.4 の TLS・DNS・プロキシ（`tests/test_tls_dns_proxy.py`。外へ出ない。`openssl` が無ければ TLS の試験は飛ばす）。標準ライブラリだけ | ○ |
| `glossary:test` | `src/Python/glossary-tools/` の試験。SPARQL の問い合わせの例（小さな JSON-LD。ビルドがあれば本物も）と、`glossary-candidates.tsv` の整合 | ○ |
| `ci:plan [base]` | `base`（省略は `main`）との差分から回すべき検査を出す。迷ったら `check`。手元用で、CI は絞らず `check` を全部回す | × |

- 手元の mise のグローバル設定に別のツールがあると、`mise install --locked` が「lockfile に無い」と失敗することがある。そのときは `mise install --locked uv node pnpm hurl npm:markdownlint-cli2 npm:@redocly/cli` のように名前を指す。
- Hurl の配布のバイナリは `libxml2.so.2` を要する。`libxml2.so.16` しか無い OS（Ubuntu 26.04 など）では動かないので、その環境ではユーザーが用意する（CI の ubuntu-24.04 は動く）。この手元では、Homebrew の Hurl を入れ、コミットしない `mise.local.toml`（`[settings] disable_tools = ["hurl"]`）で mise の Hurl を外している（2026-12-17）。

## 4. 共通お題の契約

用語集 Wiki の契約（API・SQLite・画面・初期データ）は [spec/wiki/README.md](spec/wiki/README.md)（契約の版 1.1.1。正典）と、同じフォルダの `openapi.yaml`・`schema.sql`・`seed.schema.json`・`seed.test.json`（契約テスト用の 12 語）・`seed.json`（用語集の全語。第 2 章の出力の写し）にある。契約テスト（Hurl）は `spec/wiki/tests/`（変数 `base`・`base_alt`・`framework` は README の 13.3）、実行器は `spec/wiki/run.py`、基準実装は `src/Python/wiki-stdlib/`。`app.toml` の形は README の 13。

- 項目の名前は第 2 章に揃える（[doc/plan/README.md](doc/plan/README.md) の 7.1）。契約に入れるのは `slug`・`ja`・`en`・`yomi`・`aliases`・`definition`・`category`・`relations`（`broader`・`related`・`requires`・`alternative`・`implements`）だけ。第 0 章のプランの 4 章の古い名前（`title`・`reading`・`summary`・`body`・`specs`・`prerequisite`）は使わない。
- **契約を変えたら `info.version`（`openapi.yaml`）と `spec/wiki/README.md` の版を上げ、全実装の試験をやり直す。** 上げ方は README の 12。
- `spec/wiki/` を変えるセッションは同時に 1 つだけ（順番はスーパーバイザーが決める）。
- 変えたら `mise run spec:lint` と `mise run spec:check` を通し、`mise run wiki:test src/Python/wiki-stdlib` もやり直す。
- 実装を足す・変えるときは、そのフォルダに `app.toml` を置き、`mise run wiki:test <dir>` が狙うレベルまで通ることを完了の条件にする。

## 5. 教材の書き方

- 文書は日本語。README は英語の要約を付ける。
- 版・日付・仕様の状態は一次情報（公式の文書、レジストリ）か手元の実行で確かめる。出典 URL と確認日を付ける。確かめられなかったものには【未確認】と書く。推測を事実のように書かない。
- Markdown は markdownlint の警告を出さない（行の長さ MD013 だけ外してある）。見出し・リスト・表・コードブロックの前後は空行にする。
- 用語の書き方は [content/glossary/README.md](content/glossary/README.md)（スキーマ、関係の 5 種、書き方の規則、出典）。frontmatter の項目名は契約 `spec/wiki/` と同じ。契約に無い項目（`chapters`・`sources`）だけが原稿のもの。
- カードの記法と ID の規則は [content/cards/README.md](content/cards/README.md)。カードの ID は変えない・消さない・使い回さない。

## 6. エージェントがしないこと

次は、手順書を書くだけにして、ユーザーが行う。

- クラウド（Cloudflare など）の実環境の操作（アカウント、ログイン、デプロイ、DNS）
- sudo が要る導入
- Windows 側の操作（Hyper-V、VirtualBox、`wslc.exe`）
- 実機が要る作業
- 課金を伴う操作

権限で拒まれた操作を、別の方法で通そうとしない。何を拒まれたかを報告する。

## 7. セッション記録（手元にだけ残す。push しない）

`.claude/settings.json` の `Stop`・`SessionEnd` フックが [.claude/hooks/save_session_log.py](.claude/hooks/save_session_log.py)（標準ライブラリだけ）を呼び、会話をそのつど保存する（2026-12-10 にユーザーが決めた）。**リポジトリが公開なので、記録はコミットも push もしない**（2026-12-16 にユーザーが決めた）。手元の `log/local/` に残すだけにする。

```text
log/local/<日付>-<セッションID>.md                    本体の整形版（伏せ字済み）   … コミットしない
log/local/<日付>-<セッションID>-agent-<id>.md          サブエージェントの整形版（同上）… コミットしない
log/local/raw/*.jsonl.gz                              完全な生ログ（伏せ字なし）  … 絶対にコミットしない
```

- 作業はサブエージェントが行うので、その会話（`~/.claude/projects/<slug>/<セッションID>/subagents/`）も同じ整形と伏せ字で保存する。見出しに説明・モデル・effort が出る。
- 伏せ字にするもの: トークン、メールアドレス、ホームのパス、LAN のアドレス、ローカルの名前（ホームのディレクトリ名、ログイン名、Windows のプロファイル名、`git config user.name`）、`redact-terms.txt` の語。
- **生ログ（`log/local/raw/`）は絶対にコミットしない。** メールアドレスやパスがそのまま入っている。
- `log/local/redact-terms.txt`（コミットしない）: 機械からは求められない個人の名前（ツール結果に出たものなど）を、1 行に 1 語で書く。空行と `#` で始まる行、3 字未満の語は無視する。大文字小文字は区別しない。`<redacted>` に置き換わり、`--check` でも取りこぼしとして数える。置き場は `CLAUDE_PROJECT_DIR`（あればそちら）か、このリポジトリの `log/local/`。worktree から `--check` をかけるときは `CLAUDE_PROJECT_DIR="$MAIN"` を付ける。
- 取りこぼしが出たら、規則（`REDACTIONS`）を足し、試験（`.claude/hooks/test_save_session_log.py`）にも足す。伏せ字の規則を弱めない。

## 8. 締めのチェックリスト

`/finish-session` の手順に従う。**どれかが落ちたらそこで止めて報告する。**

1. `mise run check` が通る
2. 作業記録を数字で仕上げる
3. ステージした差分に、ホームのパス・メールアドレス・個人の名前・トークンが 0 件
4. feature ブランチにコミットする
5. main へのマージと push は、検収のあとにスーパーバイザーが行う（ユーザーの確認は要らない）
