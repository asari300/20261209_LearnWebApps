# S010 `glossary-export`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s010-glossary-export` |
| worktree | `.git-worktree/s010-glossary-export` |
| 章と節 | 第 2 章 2.4 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

用語集の原稿（63 語）から、全実装の初期データ `seed.json` と JSON-LD を出す。`/glossary/seed.json`・`/glossary/terms.jsonld` の静的エンドポイント、`spec/wiki/seed.json`（写しと一致の検査）、`check_spec.py` の拡張、基準実装での確認、試験、解説の下書き。画面（2.3）と SPARQL（2.5）は範囲外。

## 決めたこと

- **seed の作り方**: `buildSeed(用語の配列, 分類)` を純粋な関数（`src/glossary/seed.ts`）にした。対称の関係は、書かれた側によらず `from < to` に入れ替え、`Map` の鍵（from, type, to）で重複を落とす。並びは文字列の `<`（コードポイント順）で揃え、Python の `from < to`（契約・SQLite の CHECK）と同じ順序にした。`sources.checked` は UTC の `YYYY-MM-DD`（YAML の日付は UTC の 0 時で読まれる）。
- **JSON-LD は seed から作る**（`buildJsonLd(seed, site)`）。`seed.json` と食い違わず、原稿を読み直さない。`@context` は文書に埋め込み、網から取らない。
- **関係の対応づけ**: `broader` → `skos:broader`、`related` → `skos:related`、`requires` → `lwa:requires`（`skos:semanticRelation` の下位）、`alternative` → `lwa:alternative`（`skos:related` の下位、`owl:SymmetricProperty`）、`implements` → `lwa:implements`（`owl:inverseOf lwa:implementedBy`）。SKOS と schema.org に当たる語があるのは `broader` と `related` だけ。出典と理由は `2-4-export.md`。対称の関係は `from < to` の 1 行だけ出し、逆向きの行は出さない（seed と 1 対 1 に保つ。問い合わせ側で `skos:related|^skos:related` と書く。2.5 で扱う）。
- **分類**: 11 個を `DefinedTermSet` かつ `skos:ConceptScheme`（`<site>/glossary/category/<id>/`）にして、語から `skos:inScheme` で指す。語の `inDefinedTermSet` は全体の集合（プラン 3.7）。分類の IRI は、まだ 2.3 に画面が無いので引けない（IRI は名前であって取得先ではない）。
- **`site`**: `astro.config.mjs` に `site: 'http://localhost:4321'` を足し、エンドポイントは `context.site` から取る。
- **seed.json の一致の確かめ方**: `pnpm glossary:seed` は `astro build` のあと `dist/glossary/seed.json` を `spec/wiki/seed.json` に `cp` する（プランの「ビルドの出力の写し」）。一致は `test/dist.test.mjs`（`pnpm test`、`portal:check` の中）で、`spec/wiki/seed.json` と `dist/glossary/seed.json` のバイト列を比べる。ビルドは原稿の検査を通ったときだけ出力するので、一致は「今の原稿からの出力」と同じ意味になる。別の生成経路（原稿を直接読む Node スクリプト）は足していない（検査を二重にしないため）。
- **基準実装での確認**: `run.py` に `seedtest <dir>` を足した（`test` と同じ起動の処理を使い、`WIKI_SEED` に `seed.json` を渡して `/api/terms` の `total` を語数と比べる。Hurl は当てない）。`check_spec.py` から基準実装の読み込み関数を呼ぶ案は、`app.py` の内部に依存し、実際の起動も確かめられないので採らなかった。mise のタスクは `wiki:seedtest`。
- **依存**: portal の devDependency に `jsonld` 9.0.0（ピン止め。`npm view jsonld version` で 9.0.0 が latest なことを 2026-12-10 に確認。プランと同じ版）。試験は `documentLoader` を「呼ばれたら失敗」にして、網に出ないことを確かめる。
- **契約の版は上げない**: `spec/wiki/README.md` の文面（10・11・13.2、ファイル表、英語の要約）だけを直した。動き（URL・状態コード・検証・`seed.schema.json`）は変えていない。ファイル表に `seed.json` の行を足したが、実装が従う規則は増えていない。版を上げる必要があるかはスーパーバイザーの判断に委ねる。
- **プランの直し**: 3.7 に、実装の状態（`glossary:seed`、JSON-LD の形、SQLite の案が契約でどうなったか）を 3 か所足した。

## やったこと

- 足した: `src/Astro/portal/src/glossary/seed.ts`・`jsonld.ts`・`collection.ts`、`src/pages/glossary/seed.json.ts`・`terms.jsonld.ts`、`test/seed.test.mjs`、`spec/wiki/seed.json`、`content/chapters/02-glossary-ontology/2-4-export.md`、この作業記録。
- 変えた: `astro.config.mjs`（`site`）、`package.json`・`pnpm-lock.yaml`（`jsonld`、スクリプト `glossary:seed`）、`test/dist.test.mjs`（一致と JSON-LD の試験）、`spec/wiki/run.py`（`seedtest`）、`spec/wiki/tools/check_spec.py`（`seed.json` にも同じ検査）、`spec/wiki/README.md`、`mise.toml`（`wiki:seedtest`・`glossary:seed`、`check` に `wiki:seedtest`）、`CLAUDE.md`、`src/Astro/portal/README.md`、`doc/plan/chapters/02-glossary-ontology.md`。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `spec/wiki/seed.json` が今の原稿の出力と一致（63 語） | `pnpm test` の「一致」の試験 | ○（63 語、関係 74 行: requires 44、related 12、broader 10、implements 5、alternative 3） |
| `seed.schema.json` に合い、SQLite に読み込めて外部キーの違反 0 | `mise run spec:check`（`check_spec.py`） | ○（`seed.json: terms=63 relations=74 fk_violations=0`。`seed.test.json` は 12 語・15 行・0 のまま） |
| 基準実装が `seed.json` で起動し `total` が 63 | `mise run wiki:seedtest src/Python/wiki-stdlib` | ○（`total = 63`、終了コード 0） |
| 原稿を 1 語だけ変えて作り直さないと `check` が落ちる | `http.md` の定義の書き出しを変えて `mise run check` | ○（終了コード 1、「`spec/wiki/seed.json` は今の原稿からの出力と一致する」が落ちた。元に戻した） |
| JSON-LD の試験が網なしで通る | `pnpm test`（`jsonld.toRDF`、`documentLoader` は呼ばれたら失敗） | ○（トリプルが 0 より多い。`dist` の `terms.jsonld` は `DefinedTerm` が 63 個） |
| `mise run check` が 0 | `LD_LIBRARY_PATH`（Hurl 用の一時の回避）を付けて実行 | ○（終了コード 0。`pnpm test` は 35 件すべて通る） |
| `glossary:seed` が冪等 | `mise run glossary:seed` を 2 回 | ○（出力が同一） |
| ステージした差分の漏洩検査 | `finish-session` の 3 | 0 件 |

## 残したこと

- 詳細ページへの JSON-LD の埋め込みは 2.3（画面）。分類の IRI（`/glossary/category/<id>/`）のページも 2.3 で決める。
- 2.5（SPARQL）への申し送り: 対称の関係は 1 方向だけが入っている。`related`・`alternative` の問い合わせは両方向（`^`）で書くこと。`lwa:` の IRI は `http://localhost:4321/glossary/vocab#`（`site` が決まれば変わる）。
- 各フレームワークの実装は `seed.json` を `WIKI_SEED` に渡せる（`chapters`・`sources`・`categories` は読み飛ばす）。語数が増えたら、基準実装は `seedtest` で全語を読めることを確かめる。
- `seed.json` を作る所は、ポータルのビルドだけ（プラン 7.1）。`spec/wiki/seed.json` を手で直さない。
- 【未確認】`astro dev` での `/glossary/seed.json` の配信（`astro build` と `astro preview` 相当の静的出力だけ確かめた）。JSON-LD を JSON-LD Playground などの外部の検証器にはかけていない（`jsonld` の `toRDF` が通ることだけ）。
