---
chapter: 1
section: 2
name: content collections
state: wip
apps: [portal]
---

# 1.2 content collections（下書き）

状態: 下書き（S025、2026-12-23）。用語とカードは、1.7 で足す。

## この節で学ぶこと

- `glob` ローダーで、アプリの外のファイルをコレクションにする
- `astro/zod` のスキーマで、frontmatter と `app.toml` を型つきにする
- `getCollection`・`getEntry`・`render` で読む
- 参照切れや書き間違いで、ビルドを落とす

作ったコードは [content.config.ts](../../../src/Astro/portal/src/content.config.ts) と [src/catalog/](../../../src/Astro/portal/src/catalog/) にある。

## 3 つのコレクション

| 名前 | 読むもの | id の例 |
| --- | --- | --- |
| `glossary` | `content/glossary/*.md`（第 2 章） | `http` |
| `chapters` | `content/chapters/*/*.md` | `01-astro-portal/1-1-skeleton` |
| `showcase` | `src/*/*/app.toml` | `Python/wiki-stdlib` |

章の原稿の frontmatter は `chapter`・`section`・`name`・`state`（`planned`・`wip`・`done`）と、任意の `apps`（実装の id）・`terms`（用語の slug）。題の鍵を `title` にしないのは、markdownlint の MD025 が frontmatter の `title` を 1 つ目の H1 と数え、本文の H1 と重なるから。

`showcase` は専用の原稿を持たず、各実装の `app.toml` をそのまま読む。項目と `level` の既定値（`L2`）は[契約の 13](../../../spec/wiki/README.md) と同じで、知らない鍵は `run.py` と同じく読み飛ばす。

## `glob` ローダー

`glob` は、`base` のフォルダから `pattern` に合うファイルを読む。`base` は `src/Astro/portal/` からの相対パスで、アプリの外も指せる。`*/*.md` は 1 階層下の Markdown だけなので、`transcripts/` のような下の階層は入らない。

> This loader requires a pattern of entry files to match using glob patterns

また、文書は対応する形式を次のように書く。

> The supported file types are Markdown, MDX, Markdoc, JSON, YAML, and TOML files.

そのため `app.toml` を読むのに、依存も自前の TOML の読み取りも要らない。

出典: <https://docs.astro.build/en/guides/content-collections/>、<https://docs.astro.build/en/reference/content-loader-reference/>（確認日 2026-12-23）

## `astro/zod` のスキーマ

> To use Zod in Astro, import the z utility from "astro/zod".

スキーマは [catalog/schema.ts](../../../src/Astro/portal/src/catalog/schema.ts) に置いた。`astro:content` に依存しないので、Node の単体試験でそのまま読める。章は `strictObject`（知らない鍵は違反）、`app.toml` は `object`（知らない鍵は捨てる）。

出典: <https://docs.astro.build/en/guides/content-collections/>（確認日 2026-12-23）

## 読む: `getCollection`・`getEntry`・`render`

- `getCollection('chapters')` はコレクションの全件を配列で返す。[catalog/collection.ts](../../../src/Astro/portal/src/catalog/collection.ts) の `loadCatalog` がこれで 3 つを読み、トップは件数を出す。
- `getEntry('glossary', 'http')` は id で 1 件を引く。
- `render(entry)` は本文を描く部品 `<Content />` を返す。用語の詳細ページ（[[slug].astro](../../../src/Astro/portal/src/pages/glossary/[slug].astro)）が使っている。章の本文を描くのは 1.5。

出典: <https://docs.astro.build/en/reference/modules/astro-content/>（確認日 2026-12-23）

## `reference()` を使わない

`reference('glossary')` は、別のコレクションの 1 件を指す項目を作る。文書は、存在の検証を読むときだと書く。

> Validation of referenced entries happens at runtime when using `getEntry()` or `getEntries()`:

手元の astro 7.4.14 では、同期のときにも参照切れを調べ、`[ERROR] [content] Invalid content reference: …` を出した。ただし `astro build` の終了コードは 0 だった（2026-12-23 に、存在しない slug を指す一時のコレクションで確かめた）。ログに ERROR が出ても CI は通るので、参照は文字列の配列にして自前で検査する。第 2 章の裁定（[2.1](../02-glossary-ontology/2-1-schema.md)）と同じで、スキーマが `astro:content` に依存しない利点もある。

出典: <https://docs.astro.build/en/reference/modules/astro-content/>（確認日 2026-12-23）

## ビルドで落とす検査

検査は 2 段に分かれる。どちらも違反を全件並べてから落とす。

| 段 | 場所 | 見るもの |
| --- | --- | --- |
| 読み込み（コレクションごと） | `content.config.ts` の `checkedGlob` と `catalog/validate.ts` | スキーマ、章の番号と置き場の一致、節の重複、`id` とフォルダ名の一致、`id` の重複 |
| ページを描くとき | `catalog/collection.ts` の `loadCatalog` | 章の `apps`・`terms` が実在するか |

- `glob` は 1 件目のスキーマ違反で止まる。`checkedGlob` は `parseData` の失敗を受け止めて生のまま入れ、読み終わったあとに全件をまとめて検査する。
- 読み込みは並行するので、別のコレクションを見る検査は読み込みの中に置けない。そのため参照の検査はページの側に置いた。`astro check` では動かず、`astro build` で落ちる。
- 別々のコレクションの違反は、同時には並ばない。先に落ちたコレクションの分だけが出る。
- `dev` でファイルを直したときは、読み込みの検査が走り直さない。再起動して確かめる。

置き場は環境変数 `CHAPTERS_DIR`・`APPS_DIR`・`GLOSSARY_DIR` で差し替えられる。試験は [test/fixtures/content/](../../../src/Astro/portal/test/fixtures/content/) を指す。

## 試してみる

1. この原稿の `state` を `todo` にして `pnpm build` を実行し、出る行を読んでから直す。
2. frontmatter に `apps: [no-such-app]` を足して、`pnpm check` は通り `pnpm build` は落ちることを確かめる。
3. `app.toml` の `kind` を `lab` にすると何が出るかを予想してから試す。
