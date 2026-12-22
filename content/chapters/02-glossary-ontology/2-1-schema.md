---
chapter: 2
section: 1
name: 用語のスキーマと検査
state: wip
apps: [portal]
---

# 2.1 用語のスキーマと検査（下書き）

状態: 下書き（S008、2026-12-10）。カードは、記法が決まってから足す。

## この節で学ぶこと

- Astro の content collections で、`glob` ローダーと Zod のスキーマを使って Markdown の frontmatter を検査する
- Zod 4 の `strictObject`、`default` と `prefault` の違い
- 1 語の形（スキーマ）と、語どうしの関係（参照・閉路・重複）を、別々の層で検査する
- 閉路を深さ優先で見つけ、`a → b → a` の道筋で報告する
- 違反を 1 件目で止めず、全件まとめて出す

作ったコードは [src/Astro/portal/src/glossary/](../../../src/Astro/portal/src/glossary/) と [content.config.ts](../../../src/Astro/portal/src/content.config.ts)。書き手向けの規則は [content/glossary/README.md](../../glossary/README.md)。

## 2 つの層

| 層 | 場所 | 見るもの |
| --- | --- | --- |
| 1 語の形 | [schema.ts](../../../src/Astro/portal/src/glossary/schema.ts)（Zod） | 型、長さ、`yomi` の文字、定義の書き方、分類、出典、知らない鍵 |
| 語どうし | [validate.ts](../../../src/Astro/portal/src/glossary/validate.ts)（Astro に依存しない関数） | ファイル名と slug、重複、参照切れ、自己参照、閉路、`related` と `broader` の重なり |

`validate` は `{ file, data }` の配列を受けて、違反の配列を返す。中でスキーマにも通すので、1 語の形の違反も同じ配列に入る。試験は Markdown の fixtures を読んで `validate` に渡すだけで済み、Astro を動かさずに各検査を確かめられる。

## strictObject と prefault

frontmatter は `z.strictObject` で書く。知らない鍵（`slug`、逆向きの関係の `narrower` など）は、黙って捨てずにエラーにする。Zod 4 の `default` は、入力が `undefined` のとき値をそのまま返してそれ以上は検査しない。そのため `relations: z.strictObject({ broader: ... }).default({})` と書くと、中の各鍵の既定値（`[]`）は入らない。`prefault({})` は、既定値を入力として検査にかけるので、中の既定値も入る。

出典: Zod の文書「Defaults and prefaults」「Objects」。`default` は parse を短絡し、`strictObject` は未知の鍵でエラーにする。<https://zod.dev/api>（確認日 2026-12-10）。`prefault` で `relations` の 5 つの鍵が `[]` で入ることは、手元で確かめた（2026-12-10、zod 4.6.7）。

## 全件をまとめて出すローダー

Astro の `glob` ローダーは、1 語のスキーマ違反で最初の 1 件だけを throw する。書き手には、全件を 1 度に見せたい。そこで [content.config.ts](../../../src/Astro/portal/src/content.config.ts) は `glob` を包み、`parseData` が失敗した語を生のまま store に入れて読み込みを続ける。読み込みのあと、store の全語を `validate` に渡し、違反が 1 件でもあれば全件を載せたエラーで落とす。`astro build` は 0 以外で終わる。

- ローダーに渡す `parseData` は、ローダーを書くときの文書にある（出典: Astro の文書「Content Loader API」<https://docs.astro.build/en/reference/content-loader-reference/>、確認日 2026-12-10）。
- 検査が走るのは、`astro build` と `astro check` の同期（違反のある原稿で、どちらも 0 以外で終わることを手元で確かめた。2026-12-10）。`astro dev` は、違反の無い原稿で起動して `/` が 200 を返した。違反のある原稿での dev の動きと、dev で原稿を直したときの差分の読み込み（`load` を通らないので再検査しない見込み）は【未確認】。
- `content/glossary/README.md` は原稿ではないので、`pattern` で除いている。
- ファイル名がそのまま ID になるよう、`generateId` を渡している。既定は大文字や記号を整えた slug にするので、`Http_2.md` が黙って `http-2` になってしまう。
- 置き場は環境変数 `GLOSSARY_DIR`（既定 `../../../content/glossary`）で差し替えられる。試験が fixtures を指す。

## reference() を使わない理由

プランの骨子は `reference('glossary')` を使う案だった。Astro の文書は、参照先の検証は `getEntry()` や `getEntries()` を使う実行時だと書く。手元の astro 7.4.14 では、ビルドの同期でも参照切れを調べて `[ERROR] [content] Invalid content reference: …` を出したが、`astro sync`・`astro build`・`astro check` はどれも終了コード 0 だった（2026-12-23 に、存在しない slug を指す一時のコレクションで確かめた）。ビルドを落とすために、この節は参照切れを自前の `validate` で、全件まとめて調べる。`reference()` を使うと、`schema.ts` が `astro:content` に依存して、Node の単体試験で読めなくなる。そこで関係は、slug の文字列の配列として検査している。2.3 の画面は `getEntry('glossary', slug)` で引く。

出典: Astro の文書「astro:content」の `reference()`。<https://docs.astro.build/en/reference/modules/astro-content/#reference>（確認日 2026-12-23）。参照切れがビルドで落ちることは、fixtures（`bad-unknown-term`）で `astro build` が 0 以外で終わることを手元で確かめた（2026-12-10）。

## 閉路の検査

`broader` と `requires` を有向グラフにして、深さ優先で歩く。訪問中の語（スタックにある語）に戻ってきたら閉路で、スタックの切り出しが道筋になる。

```ts
if (state.get(m) === 1) found.push([...stack.slice(stack.indexOf(m)), m]); // a → b → c → a
```

自己参照は閉路の検査から外し、`self-reference` として別に報告する。

## related と broader の重なり

SKOS では、`skos:related` と `skos:broaderTransitive` は互いに素でなければならない。`validate` は、`related` の組 (a, b) について、`broader` をたどって a から b に届く、または b から a に届くものを違反にする。`a broader b` と `a related b` を両方書く、あるいは `a broader b`・`b broader c`・`c related a` と書くと落ちる。

出典: SKOS Reference（W3C 勧告、2009-08-18）の整合条件（S27）。<https://www.w3.org/TR/skos-reference/>（確認日 2026-12-10）。

## 対称の関係の二重書き

`related` と `alternative` は対称。`a related b` を a の側と b の側の両方に書いても、違反にしない。どちらか片方に書けば足りる。出力（2.4）が `from < to` の 1 行にまとめる（契約 `spec/wiki/README.md` の 10 と同じ形）。

## 試してみる

1. `test/fixtures/glossary/bad-cycle-broader/` を `GLOSSARY_DIR` に指して `pnpm build` を実行し、閉路の道筋を読む。
2. `content/glossary/` に、`relations` で自分自身を指す用語を足して、`self-reference` が出ることを確かめてから消す。
3. `validate.ts` に、`alternative` と `broader` が重ならない検査を足してみる（先に落ちる fixtures を作る）。
