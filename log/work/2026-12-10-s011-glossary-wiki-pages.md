# S011 `glossary-wiki-pages`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s011-glossary-wiki-pages` |
| worktree | `.git-worktree/s011-glossary-wiki-pages` |
| 章と節 | 第 2 章 2.3 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

ポータル（`src/Astro/portal/`）に、用語集 63 語の索引（`/glossary/`）と詳細（`/glossary/<slug>/`）の静的なページを作る。逆向きの関係を導く純粋な関数、近傍の静的 SVG、1 語分の JSON-LD、試験、解説の下書き。検索・章のページ・島・ギャラリー・SPARQL・Anki は範囲外。

## 決めたこと

- **URL は `/glossary/` に揃える**（スーパーバイザーの裁定。第 1 章のプランの `/wiki/` は使わない）。`doc/plan/README.md` の 7.4 の表に 1 行足し、第 1 章のプランの 1.5・4 章・完了の定義に注記した。
- **索引の形**: タブでなく、3 つの節（五十音・ABC・分類）を 1 ページに並べ、ページ内リンクで飛ぶ。`role="tab"` と矢印キーを自作せず、島も使わず、JavaScript なしで読める。ページ内リンクの飛び先は各 `<h2>`・`<h3>` の `id`。
- **五十音**: `yomi` の 1 文字目を NFD で基底の字に戻し（濁音・半濁音）、小書きの字を大きい字に直して行を引く。行の中は `Intl.Collator('ja')`。語の無い行は出さない。ABC は `en` の NFKC の 1 文字目、英字以外は「#」。分類は `categories.json` の順で、語の無い分類も見出しを残す（今は 11 分類すべてに語がある）。
- **関係の表示の分け方**（契約 4.1 の 8 個の鍵と揃える）: 「この語から見た関係」（上位・関連・前提・代替・仕様）と「逆向きの関係（ほかの語の記述から導いた）」（下位・この語を前提にする語・実装）の 2 群。対称の 2 種は、相手の側に書かれていても前者に出す（契約の応答の `related`・`alternative` と同じ集合）。空の種類・空の群は出さない。`<ul data-rel="narrower">` のように契約の鍵名を残した。並びは slug の昇順（契約の応答と同じ。五十音順にはしていない）。
- **導出は `src/glossary/relations.ts` の `deriveRelations()`**（純粋。`Set` で重複を落とし、昇順、8 個の鍵を空でも出す）。
- **近傍の SVG**: 依存なし。座標は `neighborhood.ts` が計算し、`Neighborhood.astro` が組む。中心の語を真ん中に、つながる語を楕円の上に等間隔で置く（点は語ごとに 1 つ。複数の関係を持つ語は種類を全部持ち、線は先頭の種類の見た目）。種類は色（明暗で 4.5 以上、手元で計算）・線の形（8 通りの破線）・点のそばの文字の 3 つで区別する。`role="img"` と `<title>`・`<desc>`。図の中の語は子要素として読まれないので、辿るリンクは「関係」の一覧に任せ、図の中にリンクを置かなかった。名前は幅 10.5（全角 1・半角 0.55）で切り、全文は `<title>` に残す。
- **JSON-LD**: `jsonld.ts` に `termJsonLd(doc, slug)` を足した（`buildJsonLd()` の `@graph` からその語の節を取り、`@context` をつけるだけ。出力の形は変えていない）。`getStaticPaths()` で全語を 1 度だけ作る。`site` は `import.meta.env.SITE`。`<` は `<` にして埋める。
- **本文**: `entry.body` が空でなければ `render()` して `<section aria-label="解説">` に入れる。見出しは付けない（原稿の本文が自分の見出しを持つ）。
- **分類の IRI のページは作らない**。詳細ページの分類は `/glossary/#category-<id>` へ。JSON-LD の `/glossary/category/<id>/` は、引いても何も返らないままである。
- **共通部分**: `Base.astro` に、スキップリンク、`<main id="main">`、ヘッダーの `<nav>`（トップと用語集）を足した。トップに用語集への節を足した。CSS は既存の `--bg` 系の変数の上に、図の色の変数だけ足した（明暗の両方）。
- **言語**: ASCII だけの名前・別名は `lang="en"`、英語名は常に `lang="en"`（`src/glossary/lang.ts`）。
- **並行する試験の注意**: ビルドを回す試験を別のファイルに置くと、`node --test` が並列に動かし、`.astro/.prerender` を共有して壊れた。本文の試験は、ビルドを直列に回す `glossary-build.test.mjs` に入れた。

## やったこと

- 足した: `src/glossary/relations.ts`・`groups.ts`・`neighborhood.ts`・`lang.ts`、`src/components/TermLink.astro`・`TermList.astro`・`Neighborhood.astro`、`src/pages/glossary/index.astro`・`[slug].astro`、`test/glossary-pure.test.mjs`（9 件）・`test/glossary-pages.test.mjs`（9 件）、`content/chapters/02-glossary-ontology/2-3-pages.md`、この作業記録。
- 直した: `jsonld.ts`（`termJsonLd`）、`Base.astro`、`pages/index.astro`、`styles/global.css`、`test/glossary-build.test.mjs`（本文の試験）、`test/fixtures/glossary/ok/tls.md`（試験用の本文を足した）、ポータルの `README.md`、`CLAUDE.md`、`doc/plan/README.md`・`01-astro-portal.md`・`02-glossary-ontology.md`。
- 変えていない: `spec/wiki/`、原稿（`content/glossary/`）、スキーマ・検査、`seed.json`・JSON-LD の形。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `astro check` の error 0、ビルド、試験 | `mise run portal:check` | ○（終了コード 0。0 errors、65 ページ、試験 54 件すべて通る） |
| 索引に 63 語のリンク（3 つの見方のどれにも全語） | `test/glossary-pages.test.mjs` | ○ |
| 詳細 63 ページに DefinedTerm の JSON-LD（`terms.jsonld` の該当の節と一致） | 同上 | ○ |
| 逆向きが出る（`http` に `https` が下位） | 同上 | ○（`narrower` に https、`implemented_by` に nginx） |
| 内部リンクの切れ 0 件（ページ内リンクの飛び先も） | 同上 | ○（切れた `https` のページを一時的に外すと落ちることも確認） |
| 外部 CDN への参照が無い | 既存の `test/dist.test.mjs`（全 HTML） | ○。足して、JSON-LD 以外の `<script>` が無いことも見る |
| ビルドした HTML を目で読む | 索引と `rdf`・`http` の詳細（下記） | ○ |
| `spec/wiki/seed.json` が変わっていない | `git diff --stat` | ○（差分なし） |
| `mise run check` が 0 | `LD_LIBRARY_PATH`（Hurl 用の一時の回避）を付けて実行 | ○（終了コード 0。`md:lint` 0 件、`portal:check` の試験 54 件、`wiki:seedtest` の `total = 63`）。1 回目は fixtures の本文の見出しが `##` で MD041 に落ちたので `#` に直した |

目で読んだ結果:

- 索引: h1「用語集」→ h2「五十音」「ABC」「分類」→ h3（行・文字・分類）。ページ内リンクは行・文字・分類の見出しの `id` に飛ぶ。各語は「日本語名（英語名）」。ABC の節は英語名がリンクの文字。分類は 11 個、順は `categories.json` どおり。
- `http`（関係が最多、11 行）: h1 → h2 定義・関係・近傍の図・出てくる章・出典。関係は「逆向きの関係」だけ（保存した向きが無いので 1 群目は出ない）。下位が HTTP ヘッダー・HTTP ステータスコード・HTTPS、この語を前提にする語が 7 語、実装が nginx。`<desc>` に同じ内容。出典はリンクと確認日。
- `rdf`: 前提 IRI、下位 トリプル、この語を前提にする語 6 語。別名は空なので出ない。

## 残したこと

- 分類の IRI（`/glossary/category/<id>/`）は引けないまま（上記）。
- 検索、章のページ（`chapters` は番号の表示だけ。リンクにしていない）は未作成。章のページができたら `chapters` をリンクにする。
- 図の見た目は、ブラウザで描画していない（依頼どおり）。座標の範囲（図の中に収まる）は試験で見たが、文字どうしの重なりは目で確かめていない。近傍が 15 個を超える語が出たら見直す（今の最多は 11）。
- 【未確認】`astro dev` での本文の描画（`fs.allow`）。ビルドでの描画は試験で確かめた。
- 原稿の本文の見出しは、ページの h2「解説」の節には入れていない。原稿を書くセッションは、本文の見出しを `##` から始めること（ページの h1 の下に直接入る）。

- ステージした差分の漏洩検査: 下記の 0 件（コミット前に実行）
