# 第 2・3 章で足した用語の見直しの記録（S039、2026-12-23）

S033 が足した 8 語、S037 が足した 7 語、S031 が足した `udp` の計 16 語を、書き手とは別のエージェントが 1 語ずつ見直した記録。確認日はすべて 2026-12-23。[S029 の見直し](glossary-review-2026-12-23.md) の形式と基準に倣う。

方法: `sources` の URL をすべて取得し（全部 200）、RFC は `.txt`、PDF（Z39.19、arXiv:2003.02320）は本文を文字に起こし、ほかは取得した HTML の本文で、定義に当たる節を読んで突き合わせた。開けなかった出典は無い。長い文書は該当の節だけを読んだ。出典のアンカー `#cloze-deletion`・`#fsrs`・`#triple-store` は有る。

区分は S029 と同じ。件数: 誤り 0、必ず直す 3（直した 3）、好み 15（直した 7、直さない 8）。件数は下の表の行の数。

## 1. 1 語ずつの結果

○ は指摘なし。番号は 2〜4 の表の指摘（M = 必ず直す、P = 好み、N = 直さなかった好み）。`category`・`chapters` は指摘なし（分類の意見は 5）。

| 語（slug） | 定義 | 名前・別名 | 関係 | 出典 |
| --- | --- | --- | --- | --- |
| `spaced-repetition` | ○ | ○ | ○ | ○ |
| `anki` | P1 | ○ | ○ | ○ |
| `anki-note-type` | ○ | N1 | ○ | ○ |
| `cloze-deletion` | ○ | ○ | N2 | ○ |
| `fsrs` | ○ | ○ | ○ | ○ |
| `mathjax` | ○ | ○ | N3 | ○ |
| `guid` | M1 | N4 | ○ | M1 |
| `genanki` | ○ | ○ | P2 | ○ |
| `semantic-web` | N5 | ○ | ○ | N5 |
| `controlled-vocabulary` | ○ | ○ | ○ | P3 |
| `taxonomy` | ○ | ○ | P4 | ○ |
| `thesaurus` | P5 | ○ | ○ | ○ |
| `knowledge-graph` | ○ | ○ | N6 | P6 |
| `triple-store` | ○ | ○ | M2 | M3 |
| `shacl` | ○ | N7 | N8 | ○ |
| `udp` | ○ | ○ | P7 | ○ |

## 2. 誤り

無し。

## 3. 必ず直す（直した）

| # | 語 | 項目 | 元 | 直した後 | 根拠（URL と節） |
| --- | --- | --- | --- | --- | --- |
| M1 | `guid` | 定義、出典 | 同じ値を取り込むと既存のものを更新する（いつでも更新すると読める） | 同じ値のノートを取り込むと、設定に応じて既存のものを更新する。出典に Packaged Decks を追加 | <https://docs.ankiweb.net/manual/importing/packaged-decks>（Updating: 既定はファイル側が新しいとき。更新しない設定もある） |
| M2 | `triple-store` | 関係 | `database` との関係なし | `broader: [database]` | <https://www.w3.org/TR/ld-glossary/#rdf-database>（RDF database はデータベースの一種） |
| M3 | `triple-store` | 出典 | RDF4J の About（triplestore の語は出るが、定義を述べていない） | W3C の Linked Data Glossary と SPARQL 1.1 Overview に差し替え。定義は変えない | <https://www.w3.org/TR/ld-glossary/#triple-store>（3 つ組を蓄える RDF データベースの通称）、<https://www.w3.org/TR/sparql11-overview/>（RDF ストアの中身を SPARQL で問い合わせる） |

## 4. 好み

### 直した

| # | 語 | 項目 | 元 | 直した後 | 根拠（URL と節） |
| --- | --- | --- | --- | --- | --- |
| P1 | `anki` | 定義 | 次に出す日を決める | 次に出す時期を決める（学習中のカードは同じ日のうちにも出る） | <https://docs.ankiweb.net/manual/deck-options>（A Short Guide: 学習の段階は 10m などの分単位） |
| P2 | `genanki` | 関係 | `requires: [anki]` | `requires: [anki, anki-note-type]` | <https://github.com/kerrickstaley/genanki>（Models: `Model` はノートタイプ） |
| P3 | `controlled-vocabulary` | 出典の題 | (4 Definitions) | (4 Definitions, 5.3 Principles)（定義の後半の根拠は 5.3） | Z39.19 の 5.3 |
| P4 | `taxonomy` | 関係 | `skos` との関係なし（`thesaurus` にはある） | `related: [skos]` | <https://www.w3.org/TR/skos-reference/>（Abstract） |
| P5 | `thesaurus` | 定義 | 関係がはっきり分かる順に整理した | 決まった順に並べ、関係がはっきり分かるように組み立てた（出典は順と構造を分けて言う） | Z39.19 の 4.1、5.4.4 |
| P6 | `knowledge-graph` | 出典の題 | 節の指定なし（URL は要旨のページで、定義は本文にある） | 「1 Introduction」を追加 | <https://arxiv.org/pdf/2003.02320> の 1 |
| P7 | `udp` | 関係 | `socket` との関係なし（`socket` は `tcp` だけ） | `related: [socket]` | 章 4.4 の DNS の問い合わせ |

### 直さなかった

| # | 語 | 指摘 | 理由 |
| --- | --- | --- | --- |
| N1 | `anki-note-type` | genanki の呼び名「モデル」を別名にできる | 「モデル」はほかの分野の語と紛れる |
| N2 | `cloze-deletion` | `related` に `anki-note-type`（Cloze ノートタイプ） | 穴埋めは Anki に限らない出題の形。`anki` との関連で足りる |
| N3 | `mathjax` | `related` に `anki` | 汎用のライブラリで、Anki は使う側の 1 つ |
| N4 | `guid` | 別名に `UUID` | Anki の GUID は UUID の形式ではない |
| N5 | `semantic-web` | 出典の W3C の Activity のページは 2013-12-11 で凍結され、Data Activity に引き継がれている | 定義はページの説明と合う。「取り組み」を現在形の組織名とは言っていない |
| N6 | `knowledge-graph` | `related` に `linked-data` | 出典では公開の原則の話。`rdf` との関連で足りる |
| N7 | `shacl` | `yomi` の「しゃくる」は、仕様の本文に読みの指定が見当たらない【未確認】 | 一般の読みに合う |
| N8 | `shacl` | `related` に `owl`（推論と検査の対比） | 対比は章 2.5 にある |

## 5. 分類の意見（変えていない）

`spaced-repetition`・`fsrs`・`cloze-deletion`（`ui-ux`）と `anki`・`genanki`（`dev-process`）は、今の 11 分類に当てはまる先が無い。学習の方法と道具の分類を足すかは、ユーザーが決める。
