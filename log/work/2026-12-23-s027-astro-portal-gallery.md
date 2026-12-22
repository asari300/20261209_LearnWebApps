# S027 `astro-portal-gallery`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s027-astro-portal-gallery` |
| worktree | `.git-worktree/s027-astro-portal-gallery` |
| 章と節 | 第 1 章 1.3 |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

ギャラリーと達成度の節。静的なカードの一覧、章と実装の対応（`apps`）、サムネイル、試験、解説の下書き。

## 決めたこと

- ギャラリーはトップ `/` に置いた。実装ごとの詳細ページは作らず、章のマスからカード（`#app-<id>`）へリンクする。
- 撮影は `src/Astro/portal/scripts/shoot.py`。README 7.2 は `run.py thumb` に一本化する案だが、`spec/wiki/` はこのセッションの範囲外。起動と停止は `run.py` の `free_port`・`stop` を読み込んで使う。
- 画像の置き場は `src/assets/thumbs/`（第 0 章のプランは `public/thumbs/` で `/terms/http` を撮る案）。`<Image />` の最適化は `src/` の画像にかかる。撮るのは `/`。
- `playwright` は根の `pyproject.toml` のグループ `thumbs` に入れた（CI の `uv sync --locked` には入らない）。
- 章のマスは、原稿が無い章を「解説なし」にした（第 0 章は実装があるが原稿が無いので、「予定」とは書かない）。
- カードの概要は `app.toml` の任意の鍵 `summary`。このセッションではポータルにだけ書いた（`src/Python/` は範囲外）。
- プランの 5.2 の「最近できたもの」は作らない（`doneAt` のデータが無い）。レベルの丸は、通った結果のデータが無いので「目標レベル」の文字にした。

## やったこと

- `src/Astro/portal/`: `components/Card.astro`・`StatusBadge.astro`・`Progress.astro`、`catalog/progress.ts`、`pages/index.astro`、`content.config.ts`（`thumbnail`）、`catalog/schema.ts`（`summary`）、`app.toml`、`global.css`、`scripts/shoot.py`、サムネイル 3 枚、試験、README。
- `content/chapters/`: 既存の 9 本に `apps`（2.2 は用語だけなので無し、4.5 は別のセッションの分で無し）、1.3 の解説を新設。
- `mise.toml`（`portal:thumbs`）、`pyproject.toml`・`uv.lock`（`playwright==1.65.3`）、`CLAUDE.md`。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 検査一式 | `mise run check` | 終了コード 0 |
| ポータルの試験 | `pnpm test` | 72 件 → 75 件、失敗 0 |
| サムネイル | `mise run portal:thumbs` | 3 枚（640×400 の PNG、31538・7191・7985 バイト）。飛ばしたもの 0 |

- ステージした差分の漏洩検査: 0 件
- ブラウザでの見た目【未確認: ブラウザでの観察はユーザーが行う】

## 残したこと

- 1.4（島）への引き継ぎ: カードは `li#app-<id>.card`、状態は `card-<state>` のクラス。絞り込みは言語・種類・状態が `app.data` にある。起動のコマンドは `<dd><code>`（`CopyCommand` の対象）。トップには今 `<script>` が無い。
- 1.5（章の画面と検索）への引き継ぎ: カードの「章」と章のマスは文字だけ。章の画面ができたらリンクにする。章の `apps` は実データに入った。
- `wiki-stdlib`・`wiki-handmade` の `app.toml` に `summary` が無い。
- `summary` の鍵は、契約の 13 の表にまだ書いていない（第 0 章のセッションで足す）。
