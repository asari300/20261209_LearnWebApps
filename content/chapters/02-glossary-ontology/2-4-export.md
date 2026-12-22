---
chapter: 2
section: 4
name: 機械可読な出力
state: wip
apps: [portal, wiki-stdlib]
---

# 2.4 機械可読な出力（下書き）

状態: 下書き（S010、2026-12-10）。カードは、記法が決まってから足す。

## この節で学ぶこと

- 用語ファイル 1 枚が、`seed.json`（全実装の初期データ）と JSON-LD（意味のあるグラフ）に化ける流れ
- 「純粋な関数で作り、静的エンドポイントで出す」作りと、出力を試験で固定する方法
- 5 種の関係を、SKOS・schema.org・OWL の語に当てはめる考え方

## 流れ

```text
content/glossary/*.md ──(検査を通ったものだけ)──> buildSeed() ──> /glossary/seed.json ──> spec/wiki/seed.json（写し）
                                                       └────> buildJsonLd() ──> /glossary/terms.jsonld
```

- `src/Astro/portal/src/glossary/seed.ts` の `buildSeed(用語の配列, 分類)` は純粋な関数で、時刻を入れない。`terms` は slug の昇順、`relations` は (from, type, to) の昇順。`related`・`alternative` は、どちらの語に書かれていても `from < to` の 1 行にまとめる（2.1 の「対称の関係の二重書き」の出力側）。
- `jsonld.ts` の `buildJsonLd(seed, site)` は、できあがった `seed` から JSON-LD を作る。`seed.json` と `terms.jsonld` の内容が食い違わない。`@id` の元の `site` は `astro.config.mjs` の `site`（公開先が決まるまで `http://localhost:4321`）。
- 静的エンドポイントは `src/pages/glossary/seed.json.ts` と `terms.jsonld.ts`。原稿に違反があるとビルドが落ちるので、出力は検査済みの語だけになる。

## spec/wiki/seed.json を作り直す

原稿を直したら、次を実行して差分をコミットする。`mise run glossary:seed` でもよい。

```bash
pnpm --dir src/Astro/portal glossary:seed   # astro build のあと dist/glossary/seed.json を spec/wiki/seed.json に写す
```

写し忘れは、`pnpm test`（`mise run check` の中）が「`spec/wiki/seed.json` が今の原稿からの出力と一致する」ことを確かめて落とす。`spec/wiki/tools/check_spec.py` は、`seed.json` があれば `seed.test.json` と同じ検査（スキーマ、参照が閉じている、対称は `from < to`、SQLite に読み込んで外部キーの違反が 0 件）をかける。`mise run wiki:seedtest src/Python/wiki-stdlib` は、基準実装を `seed.json` で起動し、`/api/terms` の `total` が語数と一致することを確かめる。

契約テスト（Hurl）が使うのは、手書きの `seed.test.json`（12 語）のまま。用語集が育っても期待値が動かないようにするため。

## 関係の語彙の対応づけ

保存する 5 種の関係を、次の語に当てた（`lwa:` は自前の語彙。IRI は `<site>/glossary/vocab#`）。

| 保存する鍵 | JSON-LD のプロパティ | 当てた理由 |
| --- | --- | --- |
| `broader` | `skos:broader` | 意味がそのまま同じ。`skos:broader` は `skos:broaderTransitive` の下位で、推移的な上位は推論で導かれる |
| `related` | `skos:related` | 階層でない連想。SKOS では対称。出力は `from < to` の 1 行だけで、逆向きの行は出さない（問い合わせは `skos:related\|^skos:related` と書く） |
| `requires` | `lwa:requires`（`rdfs:subPropertyOf skos:semanticRelation`） | 「学ぶ前に知っておく」という学習の順序に当たる語が SKOS にも schema.org にも無い。`skos:semanticRelation` は概念どうしの意味の関係すべての上位なので、その下に置く |
| `alternative` | `lwa:alternative`（`rdfs:subPropertyOf skos:related`、`owl:SymmetricProperty`） | 「同じ目的に使える別の選択肢」に当たる語が無い。連想の一種なので `skos:related` の下位にした。`skos:related` と `skos:broaderTransitive` は互いに素（S27）なので、`alternative` も階層の相手には書けない |
| `implements` | `lwa:implements`（逆向きは `lwa:implementedBy`、互いに `owl:inverseOf`） | 「仕様を実装したもの」に当たる語が無い。逆向きは保存せず問い合わせで導くので、語彙の側で逆の関係を宣言する |

schema.org には、用語集の 1 語（`DefinedTerm`）と集合（`DefinedTermSet`）の型、`termCode`（集合の中でその語を指す英数字の符号。slug を入れる）、`inDefinedTermSet`、`hasDefinedTerm` はあるが、語どうしの関係を表すプロパティは無い。そのため関係は SKOS と自前の語彙で表し、語は `["DefinedTerm", "skos:Concept"]` の 2 つの型を持つ。`name`・`description` と `skos:prefLabel`・`skos:definition` は同じ値を 2 つの語彙で出す（schema.org を読む側と、SKOS を読む側のどちらにも通じるように）。分類は、11 個の `DefinedTermSet`・`skos:ConceptScheme`（IRI は索引の分類の見出しを指す `<site>/glossary/#category-<id>`。引くと索引の該当の節が開く。`isPartOf` で全体の集合に属する）にして、各語から `skos:inScheme` で指す。

## 試してみる

1. `pnpm build` のあと `dist/glossary/terms.jsonld` を開き、`https` の節点（`@id` が `…/glossary/https/`）で、`skos:broader` と `lwa:requires` が別のプロパティになっていることを確かめる。
2. `content/glossary/` の語を 1 つ直し（定義の 1 字でよい）、`pnpm test` が落ちることを確かめてから `pnpm glossary:seed` で直す。
3. `buildJsonLd` が、対称の関係を両方向に出すよう変えてみる。`test/seed.test.mjs` のどの検査が落ちるか読む。

## 出典

確認日はすべて 2026-12-10。

- schema.org の `DefinedTerm`（`termCode`、`inDefinedTermSet`）と `DefinedTermSet`（`hasDefinedTerm`）、V30.1（2026-09-16）: <https://schema.org/DefinedTerm>、<https://schema.org/DefinedTermSet>
- SKOS Reference（W3C 勧告、2009-08-18）。`skos:broader` は `skos:broaderTransitive` の下位（S22）、`skos:related` と `skos:broaderTransitive` などは `skos:semanticRelation` の下位（S21）、`skos:related` は対称（8.6.3）、`skos:related` と `skos:broaderTransitive` は互いに素（S27）: <https://www.w3.org/TR/skos-reference/>
- JSON-LD 1.1（W3C 勧告、2020-07-16）。`@context` に定義を書き、`@vocab` で既定の語彙を決める: <https://www.w3.org/TR/json-ld11/>
- `jsonld`（npm）9.0.0（`npm view jsonld version` で確認）。試験で `toRDF` を使い、`documentLoader` を「呼ばれたら失敗」にして、網に出ないことを確かめている: <https://www.npmjs.com/package/jsonld>
