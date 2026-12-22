# S037 `glossary-ontology-rest`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s037-glossary-ontology-rest` |
| worktree | `.git-worktree/s037-glossary-ontology-rest` |
| 章と節 | 第 2 章 2.5・2.6 |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

第 2 章の残り。2.5（SPARQL の道具、問い合わせの例と試験、解説、小演習）、2.6（章プランの用語の候補を TSV に統合）、11 分類に収まらない語の調べと案（決めない）、用語 5〜8 語。`src/Astro/`、`content/cards/`、`categories.json`、契約は触らない。

## 決めたこと

- 道具は `src/Python/glossary-tools/`、依存は根の `pyproject.toml` のグループ `sparql`（`pyoxigraph==0.5.14`）。独立した uv のプロジェクトにすると `pyproject.toml` と `uv.lock` が 1 組増えるだけで利点が無い。プランの `scripts/glossary/` は、`src/<言語>/` の構成に合わせて使わない。
- 試験は小さな fixture（本物の `buildJsonLd` で作った 11 語）で突き合わせる。本物の答えは語を足すたびに変わる。ビルドがあれば、本物でも「S27 の違反が無い」「分類ごとの数の和が語数」を見る。`mise.toml` は `wait_for = ["portal:check"]` で、`check` ではビルドの後に走る。
- `SERVICE` を含む問い合わせは拒む（pyoxigraph は HTTP で取りに行く）。
- 候補の表は `gap` の列を足した（分類の調べの印）。`en` は用語集にある語だけ。用語集にだけある 25 語も行にして、slug の一覧として使えるようにした。
- `status` が用語集に遅れても試験は落とさない（ほかの章のセッションに直させない）。
- 分類は変えていない（案だけ）。

## やったこと

- `src/Python/glossary-tools/`（`sparql.py`、`queries/` 5 本、`tests/`）、`mise.toml` の `glossary:test`（`check` に追加）、`pyproject.toml`・`uv.lock`。
- `content/chapters/02-glossary-ontology/2-5-semantics.md`、`2-6-candidates.md`。仕様の状態は W3C の原文で確認した。
- `doc/research/glossary-candidates.tsv`、`glossary-category-review-2026-12-23.md`。
- 用語 7 語（`semantic-web`、`controlled-vocabulary`、`taxonomy`、`thesaurus`、`knowledge-graph`、`triple-store`、`shacl`）。107 → 114 語。`spec/wiki/seed.json` は `mise run glossary:seed`。
- プラン 02（道具の置き場、版、表の列、件数）と `CLAUDE.md`。

## 数

| 項目 | 数 |
| --- | --- |
| 候補の延べ | 996 |
| 分割・関係の例の語を含み、統合前 | 936 |
| 統合で `merged` にした行 | 22 |
| 統合後 | 914（用語集にある 89、無い 825） |
| 表の行 | 961（候補に無い用語集の語 25 を含む） |
| 分類に収まらない語 | 57（用語集にある 6） |

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 全体の検査 | `mise run check` | ○（終了コード 0） |
| 用語集 55 語以上、全語に出典 | ポータルのビルド | ○（114 語） |
| `spec/wiki/seed.json` が出力と一致 | `portal:check`（84 件通過） | ○ |
| `terms.jsonld` の `toRDF` が通る | `portal:check`。pyoxigraph と `jsonld` 9.0.0 の件数が一致（2073） | ○ |
| SPARQL の問い合わせ | `mise run glossary:test`（6 件） | ○ |
| 候補の表の重複が無い | 同上 | ○ |
| 見直しの表で未裁定 0 件 | 新しい 7 語は別のエージェントの見直しをしていない | 通っていない |

- ステージした差分の漏洩検査: 0 件

## 残したこと

第 2 章に残る仕事。

- 新しい 7 語の、書き手とは別のエージェントによる見直し（プランの 3.10）。`triple-store` の定義の文は、出典（RDF4J の文書）に定義として書かれてはいない【未確認】。
- Anki のカード（プランの 7 章の目標 30 枚。第 2 章は 0 枚）。
- 各節の解説は `state: wip` のまま。
- 分類の案の決定（`glossary-category-review-2026-12-23.md`）。
- プラン §8 の演習 3・4 に当たる機能（`sameAs`、五十音の濁音の試験）は作っていない。
- 章プランの誤りの候補（この回は直していない）: 07 の「34 個」は数えると 35、21 の `r2` の日本語名が `H2`。
