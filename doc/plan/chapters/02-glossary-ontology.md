# 第 2 章 用語集 Wiki とオントロジー — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（SQLite のスキーマと契約、`spec/wiki/`）、第 1 章（ポータルの骨組み `src/Astro/portal/`）
- 見積もり: 節 6 個、セッション 6 回

## 1. ねらい

- 用語ファイル 1 枚が、Wiki のページ、各実装の `seed.json`、JSON-LD の 3 つに化ける流れを説明できる。
- 関係の語彙 7 種（上位・下位・関連・前提・代替・実装・仕様）の意味と、保存する向き・導く向きの違いが分かる。
- Astro の content collections で、スキーマ（Zod）と参照（`reference()`）を使って原稿を検査できる。
- RDF のトリプル、SKOS、OWL、JSON-LD、SPARQL の最小を、自分の用語集を材料に読める・書ける。
- 同義語と表記ゆれを、slug・`aliases`・正規化の規則で 1 語にまとめられる。

## 2. 範囲

- やること: 用語のスキーマと検査、関係の語彙、分類 11 個、初期の用語 約 60 語、Wiki の画面（索引 3 種・詳細・逆リンク・近傍の図）、`seed.json` と JSON-LD の出力、セマンティクスの読み物と SPARQL の演習、各章プランの用語候補の統合表。
- やらないこと: 推論エンジン（OWL の reasoner）、SHACL による検証、全体のグラフの 3D 表示（第 25 章のスキルツリー）、英語の定義文、各章の語の本文（各章が自分の語を書く。README 2.4）。軽く保つため、検査は Zod のスキーマと、ビルド時に参照を解決して落とす関数 1 つで済ませる。外部のトリプルストアは常駐させない。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 2.1 スキーマ | `src/Astro/portal/src/content.config.ts` の `glossary`、`content/glossary/categories.json`、`src/Astro/portal/src/glossary/validate.ts` とテスト | Zod、参照、閉路と重複の検査 | astro 7.4.14、zod 4.6.7（`astro/zod` から読む） |
| 2.2 初期の用語 | `content/glossary/*.md` 約 60 語、見直しの記録 | 定義の書き方、出典の付け方 | — |
| 2.3 Wiki の画面 | `src/Astro/portal/src/pages/glossary/` の索引と詳細 | 逆リンク、五十音の並べ替え（`Intl.Collator('ja')`）、静的 SVG | astro 7.4.14 |
| 2.4 機械可読な出力 | `/glossary/seed.json`、`/glossary/terms.jsonld`、`spec/wiki/seed.json` への複製 | schema.org の DefinedTerm、JSON-LD の `@context` | schema.org V30.1、JSON-LD 1.1、jsonld（npm）9.0.0 |
| 2.5 意味と語彙を学ぶ | `content/chapters/02-glossary-ontology/` の解説、`src/Python/glossary-tools/sparql.py` | RDF、SKOS、OWL、JSON-LD、SPARQL | RDF 1.2（Candidate）、SPARQL 1.1（勧告）/1.2（草案）、pyoxigraph 0.5.14（2026-12-23） |
| 2.6 候補の統合 | `doc/research/glossary-candidates.tsv` | 重複の統合、正典の slug の決め方 | — |

### 3.1 用語ファイルのスキーマ

ファイル名が slug（ID）になる。`^[a-z0-9]+(-[a-z0-9]+)*$`。frontmatter に `slug` は書かない（glob ローダーは `slug` があると ID に使うため、`z.strictObject` で禁止する）。

| 項目 | 型と条件 | SKOS / schema.org |
| --- | --- | --- |
| `ja` | 必須。日本語名。全用語で一意 | `skos:prefLabel@ja` / `name` |
| `en` | 必須。英語名。全用語で一意 | `skos:prefLabel@en` / `name` |
| `yomi` | 必須。`ja` の読み。ひらがなと「ー」だけ（`HTTP` は「えいちてぃーてぃーぴー」） | 五十音の索引に使う |
| `aliases` | 省略可（既定 `[]`）。略語・別名・表記ゆれ | `skos:altLabel` / `alternateName` |
| `definition` | 必須。1〜2 文、20〜160 字、「。」で終わる。見出し語そのものを含めない | `skos:definition` / `description` |
| `category` | 必須。`categories.json` の `id` のどれか 1 つ | `skos:inScheme`（分類ごと）/ `inDefinedTermSet` |
| `relations` | 省略可。`broader`、`related`、`requires`、`alternative`、`implements` の slug の配列 | 3.2 |
| `chapters` | 必須。出てくる章の番号 0〜26 の配列、1 個以上 | — |
| `sources` | 必須。1 個以上。`{ title, url, checked }`（`checked` は YYYY-MM-DD） | `skos:note` に URL |

本文（Markdown）は省略可。長い説明、図、例を書く。`seed.json` には入れない。

### 3.2 関係の語彙

保存するのは 5 種だけ。逆向きはビルド時に導き、手で書かない（食い違いを作らないため）。

| 保存する鍵 | 表示（この語の側） | 逆向きの表示 | 意味 | 写像 |
| --- | --- | --- | --- | --- |
| `broader` | 上位 | 下位 | X は Y の一種か一部。Y がより広い | `skos:broader` / `skos:narrower` |
| `related` | 関連 | 関連 | 階層でない連想。対称 | `skos:related` |
| `requires` | 前提 | この語を前提にする語 | X を学ぶ前に Y を知っておく。学習の順序 | `lwa:requires`（`skos:semanticRelation` の下位） |
| `alternative` | 代替 | 代替 | 同じ目的に使える別の選択肢。対称 | `lwa:alternative`（`skos:related` の下位） |
| `implements` | 仕様 | 実装 | X は仕様 Y を実装したソフトウェアか機能 | `lwa:implements` / `lwa:implementedBy`（`owl:inverseOf`） |

検査（`validate.ts`、ビルドで throw）: 参照先が存在する、自分自身を指さない、`broader` と `requires` に閉路が無い、`related` と `broader` の推移閉包が重ならない（SKOS の整合条件）、`ja`・`en` が正規化後に重複しない。`aliases` の重複（別名どうし、別名と他の語の `ja`・`en`）は、S008 で警告から違反に改めた（同名異義の語は片方の別名から外し、分野で修飾した別の slug にする）。対称の `related`・`alternative` を両側に書くのは違反にしない（出力で `from < to` にまとめる）。

### 3.3 分類（最上位、11 個で固定）

`protocol` プロトコルと通信（4・16 章）、`rendering` ブラウザと描画（5・25 章）、`data-api` データと API（6 章）、`framework` 言語とフレームワーク（7〜12 章）、`security` セキュリティと認証（13・14 章）、`ui-ux` UI/UX とアクセシビリティ（15 章）、`dev-process` 開発の流れとテスト（0・3・17・26 章）、`infrastructure` サーバ・コンテナ・クラウド（18〜21 章）、`hardware` ハードウェア（22 章）、`ai` LLM とエージェント（23・24 章）、`semantics` 意味とオントロジー（2 章）。分類は 1 語に 1 つ。細かい階層は `broader` で表す。分類を足すときはスーパーバイザーの承認を要する。

### 3.4 slug、同義語、表記の規則

- 正典の slug は英語名を小文字とハイフンにしたもの。略語の方が仕様や公式で使われるなら略語（`http`、`css`、`json-ld`）。
- 多義語は分野で修飾する（`token-auth`、`token-llm`）。版の違いは別の語にし、`broader` で束ねる（`http-3` → `http`）。
- `ja` はその分野の一次情報（MDN の日本語版、公式の訳）の表記に合わせ、もう一方の表記を `aliases` に入れる（例 `ja: サーバー`、`aliases: [サーバ]`）。訳語が定着していない語は `ja` に英語名をそのまま書く。
- 正規化（重複検査と各実装の検索で共通）: NFKC → 小文字 → 空白・ハイフン・中黒を除く → カタカナをひらがなに。

### 3.5 完成例

```markdown
<!-- content/glossary/json-ld.md -->
---
ja: JSON-LD
en: JSON-LD
yomi: じぇいそんえるでぃー
aliases: [JSON for Linking Data]
definition: JSON の形のまま Linked Data を書くための形式。@context で各キーを IRI に対応づけ、RDF のグラフとして読めるようにする。
category: semantics
relations:
  requires: [json, rdf]
  alternative: [turtle]
  related: [schema-org]
chapters: [2]
sources:
  - { title: JSON-LD 1.1 (W3C Recommendation), url: "https://www.w3.org/TR/json-ld11/", checked: 2026-12-09 }
---

<!-- content/glossary/content-security-policy.md -->
---
ja: コンテンツセキュリティポリシー
en: Content Security Policy
yomi: こんてんつせきゅりてぃぽりしー
aliases: [CSP]
definition: 読み込んでよいスクリプトや画像の出どころを、応答ヘッダーでブラウザーに指示する仕組み。XSS の被害を減らす。
category: security
relations:
  broader: [http-header]
  requires: [same-origin-policy]
  related: [cross-site-scripting]
chapters: [13]
sources:
  - { title: Content Security Policy Level 3 (W3C Working Draft), url: "https://www.w3.org/TR/CSP3/", checked: 2026-12-09 }
---
```

この 2 語が指す `json`、`rdf`、`turtle`、`schema-org`、`http-header`、`same-origin-policy`、`cross-site-scripting` は 2.2 の初期の語に必ず含める。

### 3.6 スキーマの骨子（2.1 で書くもの）

```ts
// src/Astro/portal/src/content.config.ts（glossary の部分）
import { defineCollection, reference } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import categories from '../../../../content/glossary/categories.json';

const ids = categories.map((c) => c.id) as [string, ...string[]], refs = z.array(reference('glossary')).default([]);
const glossary = defineCollection({
  loader: glob({ base: '../../../content/glossary', pattern: '*.md' }),
  schema: z.strictObject({
    ja: z.string().min(1), en: z.string().min(1), yomi: z.string().regex(/^[ぁ-ゖー]+$/),
    aliases: z.array(z.string()).default([]),
    definition: z.string().min(20).max(160).refine((s) => s.endsWith('。') && s.split('。').length <= 3),
    category: z.enum(ids),
    relations: z.strictObject({ broader: refs, related: refs, requires: refs, alternative: refs, implements: refs }).default({}),
    chapters: z.array(z.number().int().min(0).max(26)).min(1),
    sources: z.array(z.object({ title: z.string(), url: z.url(), checked: z.coerce.date() })).min(1),
  }),
});
```

分類の一覧を画面で引くときは、同じ JSON を `file()` ローダーの別コレクションにせず、そのまま import して使う。`reference()` は参照先の存在をビルド時には確かめない（公式の文書では「`getEntry()` か `getEntries()` を呼んだときに検証する」）。そこで `validate.ts` が全語の参照を検査し、違反が 1 件でもあれば throw する。**S008 で次のように変えた**: `reference()` は使わず、関係を slug の文字列の配列にした（`schema.ts` を `astro:content` に依存させず、Node の試験で読むため）。`validate.ts` は Astro に依存しない関数で、`content.config.ts` の `glob` ローダーを包んだ読み込みの中で全語に対して 1 度呼ばれる（`getEntries()` は使わない）ので、参照切れは `astro build` と `astro check` で必ず落ちる。

### 3.7 機械可読な出力

- `/glossary/seed.json`（Astro の静的エンドポイント。検査を通った後でしか出ない）。`pnpm glossary:seed` で `spec/wiki/seed.json` に複製する（S010 で実装。複製が今の原稿の出力と一致することは `pnpm test` が見る）。差分が安定するよう、時刻は入れず、slug 順に並べる。
- 形: `{ "version": 1, "categories": [{id, ja, en}], "terms": [{slug, ja, en, yomi, aliases, definition, category, chapters, sources}], "relations": [{from, type, to}] }`。`relations` は保存する 5 種だけ。対称の `related` と `alternative` は `from < to` に揃えて 1 行にする。
- SQLite の案（第 0 章へ提案。契約 1.0.1 で、`aliases` を別表にするなど、少し変えて採られた。正は `spec/wiki/schema.sql`）: `categories(id, ja, en)`、`terms(slug PK, ja, en, yomi, definition, category, aliases_json, chapters_json, sources_json)`、`relations(from_slug, type, to_slug, PK 3 列)`。逆向きと対称は問い合わせで導く。
- `/glossary/terms.jsonld`: `DefinedTermSet` 1 つに `hasDefinedTerm` で全語。各語は `"@type": ["DefinedTerm", "skos:Concept"]`、`termCode` に slug、`name` に `ja`（`@language: ja`）と `en`、`alternateName`、`description`、`inDefinedTermSet`、`skos:broader` などの関係。`@id` は `<site>/glossary/<slug>/`（`site` は Astro の設定。未定の間は `http://localhost:4321`）。詳細ページにも同じ 1 語分を `<script type="application/ld+json">` で埋める。S010 の実装は `@graph` に、集合・分類 11 個（`skos:ConceptScheme`）・語・自前の語彙の宣言（`lwa:`）を並べる形で、5 種の関係の対応づけは [2.4 の解説](../../../content/chapters/02-glossary-ontology/2-4-export.md)にある（詳細ページへの埋め込みは 2.3 の S011 で実装。`termJsonLd()` が同じ `@graph` からその語の節を取り出す）。

### 3.8 Wiki の画面

- `/glossary/`: 索引を 3 つの見方（五十音・ABC・分類）。五十音は `yomi` の 1 文字目で「あかさたなはまやらわ」の行に分け、`Intl.Collator('ja')` で並べる。ABC は `en` の 1 文字目、英字以外は「#」。分類は `categories.json` の順。**S011 で、タブでなく、JavaScript なしで読める 3 つの節を 1 ページに並べ、ページ内リンクで飛ぶ形にした**（島は使わない）。
- `/glossary/<slug>/`: 名前・読み・別名・定義・出典、関係（保存する 5 種と、導いた逆向き 3 種。契約 4.1 の 8 個の鍵と同じ。空の種類は出さない）、`chapters`（章のページが出来るまでは番号の表示だけ）、1 段の近傍を円周に置いた静的 SVG、その語 1 つ分の JSON-LD。逆向きは `src/glossary/relations.ts` が導く。**原稿の本文（Markdown）があれば「解説」として描く（今は 63 語とも空）**。
- 分類の IRI（`/glossary/category/<id>/`）のページは作らない。索引の分類の節（`/glossary/#category-<id>`）へのページ内リンクで足りるため。JSON-LD の分類の IRI は、この索引の節（`<site>/glossary/#category-<id>`）を指す（S021。引くと索引が開く）。
- 検索は第 1 章のポータルの方式に合わせる（3.4 の正規化を使う）。S011 では作っていない。
- 解説は [2.3 の下書き](../../../content/chapters/02-glossary-ontology/2-3-pages.md)。

### 3.9 初期の語と候補の取り込み

1. 2.2 で約 60 語を書く: semantics の語（6 節）と、2 つの完成例が指す語、各分類の頂点の語（`http`、`html`、`browser`、`database`、`web-framework` など）、第 0〜3 章が使う語。
2. 2.6 で各章プランの 6 節の候補（27 章、延べ 996。統合後 914。S037）を `doc/research/glossary-candidates.tsv`（列: `slug`、`ja`、`en`、`category`、`chapters`、`canonical`、`status`、`gap`。`en` は用語集にある語だけ。`category` は無い語では仮。S037）に集める。3.4 の正規化で `ja`・`en`・`slug` が一致するもの、略語と正式名称の組を 1 行に統合し、負けた方は `canonical` に正典の slug を書く（その表記は正典の `aliases` に入る）。
3. 本文は各章のセッションが、その章の語を書くときにこの表から slug を引いて書く。表に無い語を足すときは表にも行を足す。

### 3.10 品質の検査（見直し）

書いたエージェントとは別のエージェント（Sonnet/High）が、ファイルだけを渡されて次を 1 語ずつ判定し、`log/work/` に表で残す: 定義が見出し語を使わずに 1〜2 文で言えている、出典の URL が開けて定義と合う、`broader` が「一種か一部」として正しい、`requires` が学習の順序として妥当、`category` が妥当。食い違いはスーパーバイザーが 1 件ずつ裁定する。

## 4. 共通お題との関係

この章は共通お題のデータそのもの（`seed.json` と SQLite の 3 表の案）を出す。アプリの実装は作らない。L1 の「上位・下位・関連へのリンク」は 3.2 の 7 種の表示に読み替える。marimo と Streamlit の学習ダッシュボードも同じ `seed.json` を読む。

## 5. ポータルへの載せ方

- カード: タイトル「用語集 Wiki」、概要「Web アプリの用語を、関係（上位・前提・代替など）つきで引ける。全実装の初期データにもなる」、サムネイルは `json-ld` の詳細ページ（近傍の図が写る位置）。島の案: 近傍の図を、クリックで中心の語を切り替える小さな島にできる（初版は静的 SVG のまま）。

## 6. 用語の候補

`ontology` オントロジー、`semantic-web` セマンティック Web、`linked-data` Linked Data、`rdf` RDF、`rdf-triple` トリプル、`iri` IRI、`uri` URI、`turtle` Turtle、`json-ld` JSON-LD、`json` JSON、`rdfs` RDF スキーマ、`skos` SKOS、`owl` OWL、`sparql` SPARQL、`shacl` SHACL、`schema-org` schema.org、`defined-term` DefinedTerm、`controlled-vocabulary` 統制語彙、`taxonomy` タクソノミー、`thesaurus` シソーラス、`knowledge-graph` ナレッジグラフ、`reasoner` 推論エンジン、`triple-store` トリプルストア、`glossary` 用語集、`wiki` Wiki、`backlink` 逆リンク、`slug` スラッグ、`frontmatter` フロントマター、`yaml` YAML、`zod` Zod、`content-collection` コンテンツコレクション、`structured-data` 構造化データ、`unicode-normalization` Unicode 正規化。

関係の例: `json-ld` → `alternative` → `turtle`。`skos` → `requires` → `rdf`。`owl` → `broader` → `ontology`。`rdfs` → `related` → `owl`。`pyoxigraph`（第 8 章の候補）→ `implements` → `sparql`。

## 7. Anki のカードの例

目標 30 枚（穴埋め 20、穴埋め選択 10）。置き場は `content/cards/02-glossary-ontology/`。

```yaml
cards:
- text: RDF は、主語・述語・目的語の 3 つ組である[[トリプル]]の集まりでデータを表す。
- text: SKOS で、より広い概念を指す関係は skos:[[broader]] である。
- text: JSON-LD で、キーを IRI に対応づける仕組みを[[@context]]という。
- question: schema.org で、用語集の 1 語を表す型は[[]]である。
  choices: [DefinedTerm, DefinedTermSet, CreativeWork, Thing]
  answer: 1
- question: SKOS の整合条件では、skos:related は[[]]と重ならない。
  choices: [skos:altLabel, skos:broaderTransitive, skos:notation, skos:inScheme]
  answer: 2
```

## 8. 小演習の案

1. 2 語の `broader` で閉路を作り、`pnpm build` が落ちることを確かめる。エラーに閉路の経路（`a → b → a`）を出すよう `validate.ts` を直す。
2. `scripts/glossary/sparql.py` に、`content-security-policy` の前提を推移的にすべて出す問い合わせ（`lwa:requires+`）を足す。
3. `terms.jsonld` の各語に Wikidata の URL を `sameAs` で足せるよう、frontmatter に省略可の項目を 1 つ足す（スキーマ・出力・完成例を直す）。
4. 五十音の索引で、濁音（「が」）が「か」の行に入ることを確かめるテストを書く。

## 9. 前提と環境

- 要るもの（すべて手元にある）: node 24、pnpm、uv。S008 で portal の devDependency に `yaml`（試験が fixtures の frontmatter を読む）と `@types/node`（`content.config.ts` の `process.env`）を足した。このあと足すのは portal の devDependency の `jsonld`（JSON-LD を展開して N-Quads にできるかのテスト用）だけ。SPARQL は `uv run --locked --group sparql python -I src/Python/glossary-tools/sparql.py`（根の `pyproject.toml` の依存グループ `sparql`。インメモリ。常駐しない。S037。`src/<言語>/` の構成に合わせ、`scripts/` は作らない）。RAM 7 GB でも、600 語規模の Astro のビルドと pyoxigraph は軽い。
- **エージェントができること**: 上のすべて。外部の URL の確認は読み取りだけ。
- **ユーザーが行うこと**: なし（公開先の IRI を決めることだけ。13 節）。

## 10. セッション分割

| 順 | `<topic>` | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `glossary-schema` | 2.1。テスト用の小さな用語（`src/Astro/portal/test/fixtures/glossary/`）で、各検査が落ちる例と通る例 | 第 1 章の骨組みの後 |
| 2 | `glossary-core-terms` | 2.2。約 60 語と完成例 2 語。別のエージェントの見直し | 1 の後 |
| 3 | `glossary-wiki-pages` | 2.3 | 2 の後。4 と並行可 |
| 4 | `glossary-export` | 2.4。第 0 章に SQLite の案を渡す | 2 の後。3 と並行可 |
| 5 | `semantics-primer` | 2.5。`terms.jsonld` を pyoxigraph に読ませて問い合わせる | 4 の後 |
| 6 | `glossary-candidates` | 2.6 | 全章のプランがそろった後。いつでも可 |

## 11. 完了の定義

- `pnpm --dir src/Astro/portal build` が通り、`validate.ts` の throw が 0 件。テスト（各検査の落ちる例・通る例）が通る。
- `content/glossary/*.md` が 55 語以上、全語に `sources` が 1 個以上、見直しの表で未裁定が 0 件。
- `spec/wiki/seed.json` が `pnpm glossary:seed` の出力と一致する（`git diff --exit-code`）。
- `terms.jsonld` を `jsonld` で `toRDF` にかけてエラーが無く、トリプル数が 0 より大きい。`src/Python/glossary-tools/sparql.py` が問い合わせ（上位・前提の推移・分類別の件数など 5 本）の結果を出し、`mise run glossary:test` が通る。
- `glossary-candidates.tsv` で、`canonical` が空の行の slug と、正規化後の `ja`・`en` が重複しない（`src/Python/glossary-tools/tests/test_candidates.py`。`mise run glossary:test`）。

## 12. 他章との分担と依頼

- 第 0 章へ: `seed.json` の形と SQLite の 3 表（3.7）を契約に採るか決めてほしい。検索の正規化（3.4）を契約テストに入れるかも。
- 第 1 章へ: `src/Astro/portal/` の骨組みと、Wiki のページを置く経路（`/glossary/`）、検索の方式。`content.config.ts` の `glossary` の部分はこの章が書く。
- 全章へ: 6 節の候補は `slug` と日本語名の組で書く。語の本文は、自分の章のセッションで 3.1 のスキーマどおりに書き、`glossary-candidates.tsv` の slug を使う。第 3 章へ: カードの分類に `category` を使えるよう、`seed.json` を読む。第 24 章へ: MCP サーバは `terms.jsonld` か `seed.json` を読む。第 25 章へ: スキルツリーは `relations` を使う。

## 13. リスクと未決事項

- Astro 7 で `glob` の `base` に portal の外（`../../../content/`）を指したとき、dev サーバーの `fs.allow` に掛かるか。S008 で、build と check は通り、dev は起動して `/` が 200 を返すことを確かめた。原稿の本文を dev のページで描くところは【未確認】（2.3 で確かめ、だめなら Vite の `server.fs.allow` に足す）。`reference()` が参照切れをビルド時に落とさないことは公式の文書の記述から読んだが、Astro 7 での実際の動きは未検証。3.6 の `validate.ts` で補うので、どちらでも成り立つ。
- ユーザーに聞くこと:
  1. ポータルを公開する場合のドメイン（JSON-LD の `@id` の基になる）。決まるまで `http://localhost:4321` で出す。
  2. 定義は日本語だけでよいか（英語の定義も要るなら `definitionEn` を足す）。
  3. 初期に書く語は約 60 語でよいか（残りは各章が書く）。

## 14. 出典

- （以下すべて 2026-12-09 に確認）Astro Content collections（v7 の文書。`src/content.config.ts`、`glob()`、`z` は `astro/zod`、`reference()`）: <https://docs.astro.build/en/guides/content-collections/>
- Astro `astro:content` API（参照の検証は `getEntry()`・`getEntries()` のとき）: <https://docs.astro.build/en/reference/modules/astro-content/>。参照の検査を遅らせた変更: <https://github.com/withastro/astro/pull/12097>
- レジストリ: npm（`npm view`）で astro 7.4.14、zod 4.6.7、jsonld 9.0.0。PyPI で pyoxigraph 0.5.13（2026-10-22、<https://pypi.org/project/pyoxigraph/>）、rdflib 7.6.0、pyshacl 0.40.2
- schema.org（V30.1、2026-09-16）: <https://schema.org/DefinedTerm>、<https://schema.org/DefinedTermSet>
- SKOS Reference（W3C 勧告、2009-08-18）: <https://www.w3.org/TR/skos-reference/>。OWL 2 Overview（勧告 第 2 版、2012-12-11）: <https://www.w3.org/TR/owl2-overview/>
- W3C 標準の一覧（RDF 1.2 Concepts は Candidate、2026-11-16。RDF 1.2 Turtle は草案、2026-11-11。SPARQL 1.2 Query は草案、2026-12-01。JSON-LD 1.1 は勧告、2020-07-16）: <https://www.w3.org/TR/>、<https://www.w3.org/TR/json-ld11/>。SPARQL 1.1 Query Language（W3C 勧告、2013-03-21）: <https://www.w3.org/TR/sparql11-query/>
- Content Security Policy Level 3（W3C 草案、2026-12-08）: <https://www.w3.org/TR/CSP3/>
- exam のカードの記法: 隣の別リポジトリ（非公開）にあるカードの原稿
