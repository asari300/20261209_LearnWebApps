---
chapter: 2
section: 5
name: 意味と語彙を学ぶ
state: wip
apps: [portal]
terms: [rdf, rdf-triple, iri, rdfs, skos, owl, ontology, json-ld, turtle, sparql, shacl, semantic-web, linked-data, triple-store, knowledge-graph, thesaurus, taxonomy, controlled-vocabulary]
---

# 2.5 意味と語彙を学ぶ（下書き）

状態: 下書き（S037、2026-12-23）。カードはまだ無い。

## この節で学ぶこと

- RDF のトリプル、IRI、リテラルが、この用語集の何に当たるか
- SKOS の概念と関係、整合条件
- OWL が SKOS や RDF スキーマの先で何をするか（触りだけ）
- JSON-LD の文脈と展開
- SPARQL の基本の形と性質パス

題材は、[2.4](2-4-export.md) で出した `terms.jsonld`（用語集そのもの）。

## 仕様の状態（2026-12-23 に W3C の原文で確認）

| 仕様 | 状態と日付 | 安定版（勧告） |
| --- | --- | --- |
| [RDF 1.2 Concepts](https://www.w3.org/TR/rdf12-concepts/) | 勧告候補の草案（Candidate Recommendation Draft）、2026-11-16 | [RDF 1.1 Concepts](https://www.w3.org/TR/rdf11-concepts/)（2014-02-25） |
| [RDF 1.2 Turtle](https://www.w3.org/TR/rdf12-turtle/) | 作業草案（Working Draft）、2026-12-18 | RDF 1.1 の Turtle |
| [RDF 1.2 Semantics](https://www.w3.org/TR/rdf12-semantics/) | 勧告候補の草案、2026-12-17 | RDF 1.1 の Semantics |
| [RDF 1.2 Schema](https://www.w3.org/TR/rdf12-schema/) | 作業草案、2026-11-23 | [RDF Schema 1.1](https://www.w3.org/TR/rdf-schema/)（2014-02-25） |
| [SPARQL 1.2 Query](https://www.w3.org/TR/sparql12-query/) | 作業草案、2026-12-22 | [SPARQL 1.1 Query](https://www.w3.org/TR/sparql11-query/)（2013-03-21） |
| [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) | 勧告、2020-07-16 | 同左 |
| [SKOS Reference](https://www.w3.org/TR/skos-reference/) | 勧告、2009-08-18 | 同左 |
| [OWL 2 Overview](https://www.w3.org/TR/owl2-overview/) | 勧告（第 2 版）、2012-12-11 | 同左 |
| [SHACL](https://www.w3.org/TR/shacl/) | 勧告、2017-07-20 | 同左 |

RDF 1.2 は、トリプルを別のトリプルの目的語に使える「トリプル項」と、書字方向つきの言語タグつき文字列などを足す（Concepts の概要）。この章は 1.1 の範囲で説明する。

## RDF: 全部を 3 つ組にする

RDF のグラフは、主語・述語・目的語の 3 つ組（トリプル）の集合。RDF 1.1 では次のように決まる。

| 位置 | 置けるもの |
| --- | --- |
| 主語 | IRI か空白ノード |
| 述語 | IRI |
| 目的語 | IRI、空白ノード、リテラル |

- **IRI** はものの名前。URI を非 ASCII の文字まで広げた形。この用語集では `http://localhost:4321/glossary/etag/` が語「ETag」の名前になる（公開先が決まるまでの仮の `site`）。
- **リテラル** は値。文字列に言語タグ（`"ETag"@ja`）か、データ型の IRI（`"4"^^xsd:integer`）が付く。
- **空白ノード** は名前の無いノード。この用語集の出力には無い。

語 `skos` の節点を、Turtle 風の短い書き方にすると次のようになる（一部）。

```turtle
<http://localhost:4321/glossary/skos/>
    a skos:Concept, schema:DefinedTerm ;
    skos:prefLabel "SKOS"@ja, "Simple Knowledge Organization System"@en ;
    skos:inScheme <http://localhost:4321/glossary/#category-semantics> ;
    lwa:requires <http://localhost:4321/glossary/rdf/> ;
    lwa:chapter 2 .
```

`a` は `rdf:type` の略記。2026-12-23 の出力は、全体で 2073 トリプル（114 語）。

## SKOS: 用語集を「概念の体系」にする

SKOS は、シソーラスや分類表のような体系を RDF で書くための語彙。

| SKOS の語 | 意味 | この用語集 |
| --- | --- | --- |
| `skos:Concept` | 概念 | 1 語 |
| `skos:ConceptScheme` | 概念の集まり | 用語集全体と、11 の分類 |
| `skos:prefLabel` | 代表の名前（1 つの言語に 1 つまで。S14） | `ja`、`en` |
| `skos:altLabel` | 別の名前 | `aliases` |
| `skos:broader` / `skos:related` | 上位 / 関連 | `broader`、`related` |

押さえる点は 3 つ。

1. **`skos:broader` は推移的でない。** `etag` → `http-header` → `http` でも、`etag` → `http` は `skos:broader` のトリプルにならない。たどった結果を表すのは、別のプロパティ `skos:broaderTransitive`（`skos:broader` はその下位。S22、S24）。
2. **`skos:related` は対称（S23）で、推移的でない。** この出力は 1 方向の 1 行だけを持つので、問い合わせは両向きに読む。
3. **整合条件 S27。** `skos:related` は `skos:broaderTransitive` と互いに素。上位の上位を「関連」にしてはいけない。ビルドの `validate.ts`（[2.1](2-1-schema.md)）が同じことを原稿の段階で落とす。

`lwa:requires`（前提）は SKOS に無い関係なので、`skos:semanticRelation` の下に自前で定義した（[2.4](2-4-export.md)）。

## OWL: 触りだけ

RDF スキーマはクラスやプロパティ（`rdfs:subPropertyOf` など）を決める。OWL 2 はその先の、オントロジーを書く言語で、推論エンジン（reasoner）が書かれていない事実を導ける。この用語集が使うのは 2 つだけ。

- `owl:SymmetricProperty`: `lwa:alternative` は対称。
- `owl:inverseOf`: `lwa:implements` と `lwa:implementedBy` は逆向きの組。

データベースとの違いは**開世界仮説**。書かれていないことを「偽」とは見なさず、「分からない」とする（[OWL 2 Primer](https://www.w3.org/TR/owl2-primer/)）。だから「必須の項目が無い」を落とす検査は OWL の仕事ではない。形の検査には SHACL があり、この用語集は Zod と `validate.ts` で済ませている。

この章の道具（pyoxigraph）は**推論しない**。`owl:SymmetricProperty` と宣言しても、逆向きのトリプルは増えない。

## JSON-LD: JSON のまま RDF にする

`@context` が、短い鍵を IRI に対応づける。用語集の出力の文脈は次の形。

```json
{ "@vocab": "https://schema.org/",
  "skos": "http://www.w3.org/2004/02/skos/core#",
  "lwa": "http://localhost:4321/glossary/vocab#" }
```

`@vocab` は、接頭辞の無い鍵（`name`、`termCode`）の行き先。`skos:broader` のような書き方は接頭辞が展開される。**展開**は、文脈を当てはめて `@context` が要らない形にする処理。

```json
{ "@id": "http://localhost:4321/glossary/etag/",
  "termCode": "etag",
  "skos:broader": { "@id": "http://localhost:4321/glossary/http-header/" } }
```

これを上の文脈で展開すると次になる（`jsonld` 9.0.0 で確認）。値はすべて配列になり、文字列は `@value` に包まれる。

```json
[{ "@id": "http://localhost:4321/glossary/etag/",
   "https://schema.org/termCode": [{ "@value": "etag" }],
   "http://www.w3.org/2004/02/skos/core#broader": [{ "@id": "http://localhost:4321/glossary/http-header/" }] }]
```

`@id` がトリプルの主語、鍵が述語、値が目的語になる。`@type` は `rdf:type`、`@language` は言語タグ。

## SPARQL: 形を書いて当てはめる

問い合わせは、変数（`?x`）を含むトリプルの形（パターン）を並べ、当てはまる値の組を返す。

```sparql
PREFIX schema: <https://schema.org/>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>

SELECT ?slug WHERE {
  ?term schema:termCode "etag" ;
        skos:broader+ ?broader .
  ?broader schema:termCode ?slug .
}
ORDER BY ?slug
```

答えは `http` と `http-header`。`+` を外すと `http-header` だけになる。これが**性質パス**で、述語の位置に道順を書く。

| 書き方 | 意味 |
| --- | --- |
| `p+` | 1 回以上たどる |
| `p*` | 0 回以上 |
| `^p` | 逆向き |
| `p\|q` | どちらか |
| `p/q` | 続けてたどる |

`ASK` は、当てはまるものがあるかを `true`・`false` で返す。`GROUP BY` と `COUNT` は SQL と同じ考え方。

### 手元で動かす

[src/Python/glossary-tools/](../../../src/Python/glossary-tools/sparql.py) の `sparql.py` が、ビルドの出力を pyoxigraph 0.5.14（[PyPI](https://pypi.org/project/pyoxigraph/)、2026-12-23 に確認）のメモリ上のストアに読み込んで問い合わせる。常駐するものは無く、網にも出ない（`SERVICE` を含む問い合わせは拒む）。

```bash
mise run portal:check   # terms.jsonld を作る
uv run --locked --group sparql python -I src/Python/glossary-tools/sparql.py
```

引数に `.rq` を渡すと、それだけを実行する。`queries/` の例は次の 5 本。

| ファイル | 問い合わせ | 学ぶ形 |
| --- | --- | --- |
| `1-broader.rq` | `etag` の上位語を全部 | `+` |
| `2-requires-closure.rq` | `sparql` の前提の閉包 | `+`、`DISTINCT` |
| `3-count-by-category.rq` | 分類ごとの語数 | `GROUP BY`、`COUNT`、`LANG` |
| `4-related-both-ways.rq` | `ontology` の関連を両向きに | `\|`、`^` |
| `5-skos-integrity.rq` | S27 の違反があるか | `ASK` |

5 本目は、推論が無いので `skos:related` の下位プロパティ `lwa:alternative` を自分で並べている。

試験（`mise run glossary:test`）は、本物の `buildJsonLd` で作った 11 語の小さな JSON-LD（`tests/fixture.jsonld`）で結果を突き合わせる。本物の用語集の答えは語を足すたびに変わるため。ビルドがあれば、本物でも「整合の違反が無い」「分類ごとの数の和が語数と同じ」を確かめる。

## 小演習

1. 2 語の `broader` で閉路を作り、`pnpm --dir src/Astro/portal build` が落ちて、経路（`a → b → a`）が出ることを確かめる。
2. `queries/` に、`content-security-policy` の前提を推移的にすべて出す問い合わせ（`lwa:requires+`）を足す。`tests/test_sparql.py` の `EXPECTED` にも、fixture での答えを足す。
3. `terms.jsonld` の各語に Wikidata の URL を `sameAs` で足せるよう、frontmatter に省略可の項目を 1 つ足す（スキーマ・出力・完成例を直す）。
4. 五十音の索引で、濁音（「が」）が「か」の行に入ることを確かめるテストを書く。

## 出典

仕様は上の表。確認日はすべて 2026-12-23。SKOS の S14・S22・S23・S24・S27 は SKOS Reference の条項の番号。
