# 用語集の原稿（content/glossary/）

用語 1 語が 1 ファイル `<slug>.md`。ポータルのビルドが全語を検査し、違反が 1 件でもあれば全件を表示して失敗する。ここを読めば 1 語を書ける。

- スキーマ（Zod）: [src/Astro/portal/src/glossary/schema.ts](../../src/Astro/portal/src/glossary/schema.ts)
- 語どうしの検査（参照・閉路・重複）: [validate.ts](../../src/Astro/portal/src/glossary/validate.ts)
- 項目名・長さの上限・分類・関係の 5 種は、共通お題の契約 [spec/wiki/README.md](../../spec/wiki/README.md) の 4・7 と同じ。契約に無い項目は `chapters` と `sources` だけ（原稿のもの）。
- この README は原稿として読み込まれない（ローダーの `pattern` で除いている）。
- 分類は [categories.json](categories.json)（11 個で固定。足すときはスーパーバイザーの承認が要る。契約の分類と同じことを `mise run spec:check` が確かめる）。

## 1. ファイルと項目

ファイル名が slug（ID）になる。`^[a-z0-9]+(-[a-z0-9]+)*$`、64 字まで、`new` 以外。frontmatter に `slug` は書かない（書くと落ちる）。

```markdown
---
ja: HTTPS
en: HTTP over TLS
yomi: えいちてぃーてぃーぴーえす
aliases: []
definition: HTTP の通信を TLS で暗号化し、盗み見や改ざんを防ぐ形。サーバーの身元も証明書で確かめる。
category: protocol
relations:
  broader: [http]
chapters: [4]
sources:
  - { title: RFC 9110 HTTP Semantics (4.2.2 https URI Scheme), url: "https://www.rfc-editor.org/rfc/rfc9110#name-https-uri-scheme", checked: 2026-12-10 }
---

（本文は省略できる。長い説明、図、例を書く。seed.json には入らない）
```

| 項目 | 必須 | 規則 |
| --- | --- | --- |
| `ja` | ○ | 日本語名。1〜100 字、前後に空白を置かない |
| `en` | ○ | 英語名。同上 |
| `yomi` | ○ | `ja` の読み。ひらがなと「ー」だけ（`HTTP` は「えいちてぃーてぃーぴー」）。五十音の索引に使う |
| `aliases` | 省略可 | 略語・別名・表記ゆれ。10 個まで、各 1〜100 字 |
| `definition` | ○ | 2 の規則 |
| `category` | ○ | `categories.json` の `id` のどれか 1 つ |
| `relations` | 省略可 | 3 の 5 種。各鍵は slug の配列 |
| `chapters` | ○ | この語が出てくる章の番号（0〜26）の配列。1 個以上 |
| `sources` | ○ | 4 の出典。1 個以上 |

知らない鍵（`narrower`、`slug`、`title` など）は書けない。逆向きの関係（`narrower`、`required_by`）も書かない。`ja`・`en`・`yomi`・`aliases`・`definition` は 1 行で書く（途中に改行を入れない）。`chapters` は同じ番号を 2 回書かない。`sources[].title` は空白だけにしない。

### ja・en・別名の重複

`ja`・`en`・`aliases` は、語をまたいで重ならない。重複の判定は、次の正規化のあとで行う: NFKC → 小文字 → 空白・ハイフン・中黒を除く → カタカナをひらがなに（`サーバー` と `さーばー` は同じ）。

- 1 語の中で `ja` と `en` が同じ表記なのはよい（`JSON-LD` など）。
- 別名の重複は、同じ語の中でも、ほかの語の `ja`・`en` との間でも落ちる。同名異義の語（`CSP` など）は、片方の別名から外し、分野で修飾した別の slug にする（`token-auth`、`token-llm`）。
- `ja` はその分野の一次情報（MDN の日本語版、公式の訳）の表記に合わせ、もう一方の表記を `aliases` に入れる（`ja: サーバー`、`aliases: [サーバ]`）。訳語が定着していない語は `ja` に英語名をそのまま書く。
- 正典の slug は英語名を小文字とハイフンにしたもの。略語の方が仕様や公式で使われるなら略語（`http`、`css`、`json-ld`）。版の違いは別の語にし、`broader` で束ねる（`http-3` → `http`）。

## 2. 定義の書き方

- 20〜160 字（コードポイントで数える）。1〜2 文。「。」で終える。
- 見出し語（`ja`・`en`）そのものを含めない。英数字の名前は語の切れ目で探す（`IP` は `description` に当たらない）。別名（`CSP` など）は検査しないが、使わない。
- 定義は意味を言う文。「〜のこと」「〜である」と言い切り、評価や宣伝を書かない。出典に書いてあることと合わせる。
- 契約（API）の上限は 500 字。ここの 160 字はそれより厳しい（原稿だけの規則）。

## 3. 関係の 5 種

保存するのは 5 種だけ。逆向き（下位、前提にされる側、実装）はビルドで導くので、**手で書かない**。

| 鍵 | 意味 | 使い分け |
| --- | --- | --- |
| `broader` | 上位 | この語は挙げた語の「一種か一部」。`https` → `http`、`http-3` → `http`。「一種か一部」と言えないものは `broader` にしない |
| `related` | 関連 | 階層でない連想。対称。`broader` で届く相手（上位の上位を含む）には使えない |
| `requires` | 前提 | この語を学ぶ前に知っておく語。学習の順序。`csrf` → `cookie` |
| `alternative` | 代替 | 同じ目的に使える別の選択肢。対称。`http-2` ↔ `http-3`。`broader` で届く相手には使えない（`related` と同じ） |
| `implements` | 仕様 | この語は、挙げた仕様を実装したソフトウェアか機能。`nginx` → `http` |

検査で落ちるもの:

- 先の語が無い（`unknown-term`）。自分自身を指す（`self-reference`）。同じ先を 2 回書く（`duplicate-relation`）。
- `broader` と `requires` の閉路。道筋が `a → b → c → a` の形で出る。
- `related` か `alternative` の相手が、`broader` をたどって届く（`related-overlaps-broader`。SKOS の整合条件。`alternative` は `skos:related` の部分プロパティ）。
- 対称の 2 種（`related`・`alternative`）を両側に書くのは**よい**。どちらか片方に書けば足りる。出力（2.4）が `from < to` の 1 行にまとめる。

## 4. 出典（sources）

1 語に 1 個以上。`{ title, url, checked }` の形で、`checked` は URL を開いて確かめた日（`YYYY-MM-DD`、日付は引用符なしで書く）。実在しない日（`2026-02-31` など）は落ちる。YAML のパーサーは存在しない日を翌月に繰り上げて黙って通すので、読み込み（`content.config.ts`）が frontmatter の日付を文字列のまま検査に渡している。`url` は `http` か `https`。

- 一次情報を選ぶ（RFC、W3C、WHATWG、MDN、公式の文書）。定義が出典の内容と合っていること。
- 開けなかった URL、定義と合うか確かめていないものは、出典に書かない。語を書かずに報告する。
- 推測で書かない。

## 5. 検査の動かし方

```bash
cd src/Astro/portal
pnpm build        # 全語を検査。違反があれば全件を出して失敗する
pnpm test         # validate の各検査の試験（落ちる例・通る例）
GLOSSARY_DIR=test/fixtures/glossary/bad-cycle-broader pnpm build   # 別の置き場を指す（試験用）
```

違反の表示は `ファイル名: [検査の名前] 説明`。検査の名前は `slug`・`schema`・`duplicate-slug`・`duplicate-name`・`duplicate-alias`・`definition-contains-name`・`unknown-term`・`self-reference`・`duplicate-relation`・`cycle`・`related-overlaps-broader`。`schema` は 1 語の形（型・長さ・書き方の規則・分類・出典）の違反。

## Summary (English)

One glossary term is one Markdown file, `content/glossary/<slug>.md`; the file name is the slug. The frontmatter is validated by a Zod schema (`schema.ts`), and cross-term rules (unknown or self references, cycles in `broader`/`requires`, duplicate names and aliases, `related` or `alternative` overlapping `broader`) by a pure function (`validate.ts`). The portal build lists all violations and fails if there is at least one. Field names, length limits, the 11 categories (`categories.json`) and the 5 stored relation types (`broader`, `related`, `requires`, `alternative`, `implements`) match the shared contract in `spec/wiki/`; only `chapters` and `sources` are manuscript-only. Reverse relations are derived, never written; writing a symmetric relation (`related`, `alternative`) on both sides is allowed. Every term needs at least one source with a URL and a check date.
