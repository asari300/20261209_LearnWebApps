# S025 `astro-portal-content`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s025-astro-portal-content` |
| worktree | `.git-worktree/s025-astro-portal-content` |
| 章と節 | 第 1 章 1.2 |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

content collections の節。`chapters`・`showcase`（各実装の `app.toml`）のコレクション、参照の検査、fixtures と試験、解説の下書き。ページ（ギャラリー、章の画面）は作らない。依存は足さない。

## 決めたこと

- `app.toml` は Astro の `glob` がそのまま読む（対応する形式に TOML がある）。依存も自前の読み取りも足していない。
- `app.toml` のスキーマは知らない鍵を捨てる。`level` の省略は `L2`（契約の 13.1、`run.py` と同じ）。`kind = "server"` 以外では `level` に意味は無い。
- 章の題の鍵は `name`。`title` は markdownlint の MD025 にかかった（9 本で 9 件）。
- プランの `src/lib/relations.ts` は作らず、`src/glossary/` に揃えて `src/catalog/`（`schema.ts`・`validate.ts`・`collection.ts`）にした。違反の型と整形は `glossary/validate.ts` を使う。
- `reference()` は使わない（第 2 章と同じ）。astro 7.4.14 は参照切れを同期で `[ERROR]` に出すが、`astro build` の終了コードは 0 だった。
- 参照の検査は `loadCatalog`（ページを描くとき）で行う。読み込みは並行するため。`astro check` では動かない。
- 置き場の環境変数は、既にある `GLOSSARY_DIR` に揃えて `CHAPTERS_DIR`・`APPS_DIR` にした。プランの `PORTAL_CONTENT_DIR` と「見本のデータ」の表示は作っていない。
- `astro build` を回す試験は `test/build.test.mjs` にまとめた（`glossary-build.test.mjs` から改名）。`.astro/` を共有するので直列にする。

## やったこと

- `src/Astro/portal/`: `content.config.ts`（`checkedGlob` と 2 コレクション）、`src/catalog/`、`pages/index.astro`（件数の 1 行）、試験と fixtures、README。
- `content/chapters/`: 既存の 9 本に frontmatter（`chapter`・`section`・`name`・`state: wip`）を足し、1.2 の解説を新設。
- `CLAUDE.md` の該当行。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 検査一式 | `mise run check` | 終了コード 0 |
| ポータルの試験 | `pnpm test` | 62 件 → 72 件、失敗 0 |
| コレクションの件数 | `test/dist.test.mjs` | 用語 91、章 10、実装 3 |
| 壊れた参照でビルドが 0 以外 | `test/build.test.mjs` | ○ |
| `spec/wiki/seed.json` が変わらない | `git status` | ○ |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- 1.3 への引き継ぎ:
  - データは `loadCatalog()`（`src/catalog/collection.ts`）から取る。新しいページもこれを通すと参照の検査が効く。
  - 章の `apps`・`terms` は、実際の原稿ではまだ 1 本も書いていない。27 マスのスタンプ帳には章と実装の対応が要るので、1.3 で `apps` を書く。
  - `showcase` の id は `<言語>/<名前>`。章の `apps` は `data.id`（フォルダ名）で指す。
  - カードの `summary`・サムネイルは `app.toml` に無い。要るなら鍵を足す（契約の 13 に足せる。`appSchema` にも足す）。
  - `level` は「狙うレベル」で、通ったレベルではない。
- 第 4 章などで `content/chapters/` に足す `.md` には frontmatter が要る。無いと取り込んだあとの `portal:check` が落ちる。
- [2.1 の解説](../../content/chapters/02-glossary-ontology/2-1-schema.md) の「ビルドの同期では存在を確かめない」は、7.4.14 の実際の動き（`[ERROR]` は出る）と少し違う。本文は直していない。
