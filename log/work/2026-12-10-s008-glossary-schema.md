# S008 `glossary-schema`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s008-glossary-schema` |
| worktree | `.git-worktree/s008-glossary-schema` |
| 章と節 | 第 2 章 2.1 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

用語の原稿（Markdown の frontmatter）のスキーマと、参照・閉路・重複の検査を作る。約 60 語の原稿、画面（2.3）、`seed.json` と JSON-LD（2.4）は作らない。

## 決めたこと

- **2 層に分けた**。1 語の形は `schema.ts`（Zod）、語どうしは `validate.ts`（Astro に依存しない関数）。`validate` は `{ file, data }` の配列を受け、中でスキーマにも通すので、1 語の形の違反も同じ配列に全件入る。Markdown の fixtures を読んで渡すだけで、Astro を動かさずに各検査を試験できる。
- **`reference()` を使わない**。参照は slug の文字列の配列にし、存在を `validate` が検査する。理由: `reference()` は `astro:content` に依存して `schema.ts` が Node の試験で読めなくなる。Astro の文書でも、参照の存在はビルドの同期では確かめない。2.3 は `getEntry('glossary', slug)` で引く。プランの 3.6 の骨子から外れたので、プランを直した。
- **ビルドで落とす場所は、`glob` ローダーを包む読み込み**（`content.config.ts`）。`glob` は 1 語のスキーマ違反で 1 件目だけ throw するので、`parseData` を包んで失敗した語を生のまま入れ、読み込みのあとに全語を `validate` する。`astro build` と `astro check` の同期で動く。`generateId` はファイル名の拡張子を除いたものにした（既定の ID は大文字や記号を整えるので、`Http_2.md` が黙って `http-2` になる）。`README.md` は `pattern` で除いた。
- **対称の関係（`related`・`alternative`）を両側に書くのは違反にしない**。プラン 3.2・3.7 は、逆向きを手で書かせない（向きのある 3 種は逆向きの鍵が無い）、対称は出力で `from < to` の 1 行にまとめる、と読めるため。片側だけでも足りる。
- **別名の重複は違反**（プランは警告としていたが、依頼は違反に数えていた）。別名どうし、別名と他の語の `ja`・`en` の重複。1 語の中の `ja` と `en` が同じ表記（`JSON-LD`）は許す。同名異義は片方の別名から外す。プランを直した。
- 契約と原稿の項目名・長さ・分類・関係の 5 種は一致させた。定義の上限は原稿の規則の 160 字（契約は 500）。`checked` は YAML の日付（Astro は Date にする）か `YYYY-MM-DD` の文字列。
- **足した依存は 2 つ（devDependency、どちらも `--save-exact`）**: `yaml` 2.9.1（試験が fixtures の frontmatter を読む。Node に YAML の読み込みは無い）、`@types/node` 26.6.11（`content.config.ts` の `process.env` を `astro check` が通すため）。
- 試験は `node --test test/` のまま。Node 26 の型の除去で `.mjs` から `.ts` を直接 import できるので、TypeScript 用の道具は足していない。試験ファイルは `.mjs`（`@types/node` を試験に要求しない、既存の `dist.test.mjs` と同じ形）。ビルドの試験は `astro.mjs build --outDir <一時フォルダ>` を子プロセスで動かし、`dist/` に触れない。

## やったこと

- `content/glossary/categories.json`（契約の `seed.test.json` の `categories` と同じ 11 個）、見本の用語 `http.md`・`https.md`、`README.md`（書き方）。
- `src/Astro/portal/src/glossary/schema.ts`・`validate.ts`、`src/content.config.ts`。
- 試験: `test/glossary.test.mjs`、`test/glossary-build.test.mjs`、`test/fixtures/glossary/`（`ok` 6 語、落ちる例 15 ディレクトリ。`bad-definition` と `bad-fields` は、1 ファイル 1 違反の束）。
- `spec/wiki/tools/check_spec.py` に 1 項目（`categories.json` が契約の分類と同じ）。
- 解説の下書き `content/chapters/02-glossary-ontology/2-1-schema.md`。`CLAUDE.md` の 2 章の表と 5 章、ポータルの README、プラン `02-glossary-ontology.md`（3.2・3.6・9・13）を直した。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `portal:check` が 0、`astro check` の error 0、ビルド、試験 | `mise run check` の中で実行。error 0、試験 27 件（既存 3 件、検査 21 件、ビルド 3 件）がすべて通る | ○ |
| 各検査に落ちる例と通る例の試験 | `glossary.test.mjs`。落ちる例 15 ディレクトリ、通る例 `ok`、`slug`・`duplicate-slug`・正規化の単体 | ○ |
| 壊れた fixtures で `astro build` が 0 以外 | `glossary-build.test.mjs`（`bad-unknown-term`、`bad-definition`。通る原稿の `ok` は 0） | ○ |
| `categories.json` が契約と一致し、`spec:check` で確かめる | `mise run spec:check`。わざと 1 字変えて `NG` が出て終了コード 1 になることを確かめてから戻した | ○ |
| `mise run check` | `LD_LIBRARY_PATH` を付けて実行。終了コード 0 | ○ |
| ステージした差分の漏洩検査 | 下の記録 | 0 件 |

## 残したこと

- `spec/wiki/README.md` の 11（`spec:check` の検査の一覧）には、今回足した 1 項目を書いていない（契約の文書に触れない約束のため）。`check_spec.py` の docstring には書いた。
- dev サーバー: 違反の無い原稿で起動して `/` が 200 を返すことまで。違反のある原稿での dev の動き、dev で原稿を直したときの再検査（`load` を通らず、しない見込み）、原稿の本文をページで描くときの `fs.allow` は【未確認】（2.3 で確かめる）。
- `checked`（確認日）が未来の日付でも通る。日付として存在しない `2026-02-31` の扱いは、`Date` への変換に任せている。
- 2 語の見本の定義は、契約の `seed.test.json` の文面と同じ。`https` の `relations` は `broader: [http]` だけ（`tls` などの語がまだ無いため）。
