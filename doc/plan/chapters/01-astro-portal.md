# 第 1 章 Astro ポータル — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（規約、mise、最小の CSS 変数、`content/` の置き場）。第 2 章の用語が無くても、見本の原稿（fixtures）で動く
- 見積もり: 節 6 個、セッション 7 回

## 1. ねらい

- Astro のページ・レイアウト・ルーティング（`src/pages/`）と、静的に出す部分と島（client ディレクティブ）の境目を説明できる。
- content collections（`src/content.config.ts`、`glob()` ローダー、`astro/zod`、`reference()`）で、アプリの外にある `content/` を型つきで読める。
- 1 つのページに Svelte と React の島を混ぜ、`client:load`・`client:idle`・`client:visible`・`client:only` の違いを、出力された JS の量で比べられる。
- SSG と SSR（アダプタ）とアクションの違いを、同じポータルの中の 1 ページずつで確かめられる。
- 成果物を「サムネイル・タイトル・短い概要・状態」のカードで並べ、作るたびにポータルが育つ仕組みを持てる。

## 2. 範囲

やること:

- `src/Astro/portal/` に Astro のサイトを作る。トップのギャラリー、Wiki、章のページ、検索、実験のページ（`/lab/`）。
- `content/glossary/`・`content/chapters/`・`content/showcase/`（成果物のカード。12 章で第 0 章に依頼）を content collections で読み、参照切れでビルドを止める。
- サムネイルの自動撮影（Playwright）、状態のバッジ、達成度の表示。
- 手元での `dev`・`build`・`preview` と、Node の単体試験・Playwright の画面試験。

やらないこと:

- 公開のデプロイ（Cloudflare など）。アダプタは `@astrojs/node` だけにし、Cloudflare のアダプタは第 21 章に回す。
- 見た目の作り込み（配色・タイポグラフィ・アクセシビリティの監査）は第 15 章。この章は CSS 変数を使った最小の見た目まで。
- 用語の中身と関係の語彙の設計は第 2 章。Three.js の成果物の中身は第 25 章、レンダリング方式の見比べの中身は第 5 章。この章は載せる枠だけを作る。

## 3. 節立て

版はすべて 2026-12-09 に `npm view` で確認した（14 章）。`package.json` には完全な版で固定する。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 1.1 骨組み | `astro.config.mjs`、`src/layouts/Base.astro`、`src/pages/index.astro`、`/healthz` を返す `src/pages/healthz.ts`、最小の `src/styles/global.css` | ページとレイアウト、`Astro.props`、スロット、静的なエンドポイント。Astro 7 の Rust コンパイラが不正な HTML をエラーにすること | astro 7.4.14、Node は根の `mise.toml`（26。engines は `>=22.23.4`）、pnpm 12.28.0（立案時は 12.14.0。S006 で 2026-12-10 に確認し直した）、typescript 6.0.3（最新は 7.0.2 だが、`@astrojs/check` 0.9.12 の peer が `^5 \|\| ^6`） |
| 1.2 content collections | `src/content.config.ts`（`glossary`・`chapters`・`showcase`）、`src/lib/relations.ts`（参照の検査。純粋な関数）、`test/fixtures/content/` | `glob({ base, pattern })`、`astro/zod` のスキーマ、`reference()`、`getCollection`・`getEntry`・`render`。`reference()` の存在確認は実行時にしか行われないので、自前の検査で止める | astro 7.4.14（`astro:content`、`astro/loaders`） |
| 1.3 ギャラリーと達成度 | `src/components/Card.astro`・`StatusBadge.astro`・`Progress.astro`、`scripts/shoot.py`（サムネイル撮影） | 静的な HTML だけで作る一覧、`image()` スキーマと `<Image />` による画像の最適化、ビルド時の集計 | astro 7.4.14、Python の playwright 1.65.3（uv） |
| 1.4 島と混在 | `src/islands/GalleryFilter.svelte`（絞り込み）、`src/islands/CopyCommand.tsx`（React。起動のコマンドの複写）、`src/pages/lab/directives.astro`、`src/components/IslandFrame.astro`、`src/components/DevEmbed.astro` | client ディレクティブ 5 種の比較、Svelte と React の混在、島どうしの状態の共有（nanostores は使わず `CustomEvent` で足りる範囲に留める）、`client:only` が要る場面（WebGL） | @astrojs/svelte 9.1.6・svelte 5.60.2、@astrojs/react 7.1.9・react 19.3.1 |
| 1.5 Wiki・章・検索（**Wiki のページの分は S011 で第 2 章の 2.3 が作った。URL は `/glossary/`。README 7.4**） | ~~`src/pages/wiki/index.astro`・`wiki/[slug].astro`~~ → `src/pages/glossary/`、`src/pages/chapters/[slug].astro`、`src/pages/search.astro`、`<ClientRouter />` | 動的ルートと `getStaticPaths`、JSON-LD（`DefinedTerm`・`DefinedTermSet`）、Pagefind の後処理、View Transitions（`transition:name`・`transition:persist`） | pagefind 1.6.0（CLI。Component UI は 1.5.0 から）、`astro:transitions` |
| 1.6 SSR・アダプタ・アクション | `src/pages/lab/ssr.astro`（`export const prerender = false`）、`src/actions/index.ts`（`markRead`）、`src/pages/lab/actions.astro` | `output: 'static'` のまま一部だけ要求時に描く、アダプタの役割、`defineAction({ accept: 'form', input, handler })` と入力の検証、Cookie への保存 | @astrojs/node 11.1.15（peer は astro `^7.2.1`） |

### 3.1 置き場所と設定の決まり

- `src/Astro/portal/` の中身: `astro.config.mjs`、`package.json`、`src/{pages,layouts,components,islands,lib,actions,styles}/`、`scripts/`、`test/`（Node の試験）、`tests/`（Playwright。GlobeMode と同じく Python）、`README.md`。
- 原稿の場所は環境変数 `PORTAL_CONTENT_DIR` で変えられるようにし、既定はリポジトリの根の `content/`（`new URL('../../../content/', import.meta.url)`）。無いときは `test/fixtures/content/` で動き、画面の上部に「見本のデータ」と出す（GlobeMode の `REVIEW_VARIANTS_DIR` と同じ考え方）。
- `astro.config.mjs` は `output: 'static'`、`adapter: node({ mode: 'standalone' })`（1.6 から）、`integrations: [svelte(), react({ include: ['**/*.tsx'] })]`、`server: { port: 4321 }`、`devToolbar: { enabled: false }`。
- `package.json` の scripts:

```json
{
  "dev": "astro dev",
  "build": "astro build && pagefind --site dist/client",
  "preview": "astro preview",
  "check": "astro check",
  "test": "node --test test/*.test.mjs",
  "thumbs": "uv run scripts/shoot.py"
}
```

- アダプタを入れる前（1.1〜1.5）は出力先が `dist/` なので、Pagefind の `--site` は `dist` にし、1.6 で `dist/client` に直す。

### 3.2 `showcase` のスキーマ（案）

`content/showcase/<slug>.yaml` に 1 成果物 1 ファイル。`glob({ pattern: '*.yaml' })` で読む。

| 項目 | 型 | 意味 |
| --- | --- | --- |
| `title` | 文字列 | カードの題 |
| `summary` | 文字列（40〜60 字。zod で長さを検査） | 短い概要 |
| `chapter` | `reference('chapters')` | 属する章 |
| `kind` | `server` / `client` / `static` | 見せ方の分岐 |
| `status` | `planned` / `wip` / `done` | 状態のバッジ |
| `level` | `L0`〜`L5` の配列（任意） | 通った契約テストのレベル |
| `thumbnail` | `image()`（任意） | `content/showcase/thumbs/<slug>.png` |
| `run` | `{ cwd, command, port }`（`server` のとき必須） | 起動のコマンド |
| `island` | 文字列（`client` のとき必須） | `src/islands/registry.ts` の名前 |
| `tags` | 文字列の配列 | 絞り込み |

## 4. 共通お題との関係

- ポータル自身は共通お題の実装ではない。ただし L0 の約束に合わせて `/healthz`（静的なテキスト `ok`）とトップのフレームワーク名（Astro）を出し、契約テストの L0 だけを当てられるようにする。
- L1（読む）の Wiki のページを、静的に出す。URL は `/glossary/`、`/glossary/<slug>/`（S011 の裁定。当初の `/wiki/` は使わない。README 7.4）。各実装と見比べる「基準の見た目」になる。
- 各実装は `content/showcase/wiki-<framework>.yaml` を足すだけでギャラリーに載る。`level` は契約テストの結果から書く（17 章に依頼）。

## 5. ポータルへの載せ方

### 5.1 カードの案（この章の分）

| タイトル | 概要（40〜60 字） | サムネイルに写すもの |
| --- | --- | --- |
| Astro ポータル | 全章の成果物をサムネイル付きで並べ、状態と達成度を一目で示す入口のサイト | トップのギャラリーと進捗の帯 |
| client ディレクティブ比較 | 5 種の client ディレクティブで同じ島を読み、JS の量と hydrate の時機を並べて比べる | `/lab/directives` の比較表 |
| 用語集 Wiki（静的版） | content collections で用語を読み、関係のリンクと JSON-LD を付けて静的に出す Wiki | 用語 1 件の詳細ページ |

### 5.2 達成感を出す見せ方（ユーザーの要望への具体案）

- **点灯するギャラリー**: `status` が `planned` のカードはサムネイルを `filter: grayscale(1); opacity: .5` で暗く、`wip` は半分、`done` で色が付く。作り終えるたびにカードが 1 枚ずつ点く。
- **27 マスのスタンプ帳**: トップの上部に第 0〜26 章のマスを並べ、章の `showcase` がすべて `done` ならマスを塗る。全体の割合（例 `7 / 27 章`）を `<progress>` で出す。集計はビルド時に行い、JS は使わない。
- **契約レベルのバッジ**: 各 Wiki 実装のカードに `L0 L1 L2` の 3 つの丸を出し、通ったものを塗る。フレームワーク同士で並ぶので、揃っていく様子が見える。
- **最近できたもの**: `done` になった順（`content/showcase` の git の更新日ではなく、YAML の `doneAt` を任意で持つ）に新しい 3 枚を上に大きく出す。
- 島にするのは絞り込み（`client:load`）とコマンドの複写（`client:visible`）だけ。並び・バッジ・進捗は静的な HTML。

### 5.3 成果物の種類ごとの見せ方

- **サーバで動くもの（`kind: server`。Django、Rails など）**: 本番のビルドでは、サムネイル・起動のコマンド（`run.cwd` で `cd` してから `run.command`）・ポート番号を出す。`import.meta.env.DEV` のときだけ、`DevEmbed.astro` が `http://localhost:<port>/healthz` を島から問い合わせ、応答があれば `<iframe sandbox="allow-scripts allow-forms" src="http://localhost:<port>/">` で埋め込む。応答が無ければ「起動していません」とコマンドを出す。URL は `localhost` と `127.0.0.1` だけを許す。
- **クライアントだけで動くもの（`kind: client`。Three.js、レンダリング方式の見比べ）**: 担当の章が `src/Astro/portal/src/islands/<slug>/` に部品を置き、`src/islands/registry.ts` に 1 行足す。`/lab/<slug>/` を `IslandFrame.astro` が描き、WebGL を使うものは `client:only="svelte"`、それ以外は `client:visible` にする。部品の外枠（題・概要・出典・戻るリンク）は枠の側が持つ。
- **静的なもの（`kind: static`）**: 解説のページや図。カードから章のページへリンクするだけ。

### 5.4 サムネイルの撮影

`scripts/shoot.py` は `content/showcase/*.yaml` を読み、`kind: server` は `run.port` を、それ以外は `astro preview` の `/lab/<slug>/` を 1280×800 で撮り、640×400 に縮めて `content/showcase/thumbs/<slug>.png` に書く。起動していないものは飛ばして一覧を出す（失敗にはしない）。

## 6. 用語の候補

slug と日本語名（30 個）:

`astro`（Astro）、`islands-architecture`（アイランドアーキテクチャ）、`island`（島）、`hydration`（ハイドレーション）、`partial-hydration`（部分ハイドレーション）、`client-directive`（client ディレクティブ）、`server-island`（サーバーアイランド）、`content-collections`（content collections）、`content-loader`（コンテンツローダー）、`zod`（Zod）、`frontmatter`（フロントマター）、`static-site-generation`（SSG）、`server-side-rendering`（SSR）、`on-demand-rendering`（要求時レンダリング）、`prerender`（事前レンダリング）、`adapter`（アダプタ）、`astro-actions`（Astro Actions）、`view-transitions-api`（View Transitions API）、`client-side-routing`（クライアント側ルーティング）、`dynamic-route`（動的ルート）、`layout`（レイアウト）、`slot`（スロット）、`vite`（Vite）、`rolldown`（Rolldown）、`pagefind`（Pagefind）、`static-search-index`（静的検索インデックス）、`json-ld`（JSON-LD）、`schema-org`（schema.org）、`defined-term`（DefinedTerm）、`mpa`（マルチページアプリケーション）

関係の例:

- `island` 上位 `islands-architecture`
- `partial-hydration` 前提 `hydration`
- `on-demand-rendering` 前提 `adapter`
- `defined-term` 仕様 `schema-org`、`json-ld` 関連 `schema-org`
- `static-site-generation` 代替 `server-side-rendering`

## 7. Anki のカードの例

目標は 40 枚（穴埋め 28、穴埋め選択 12）。原稿は `content/cards/01-astro-portal/`。

```yaml
- text: Astro で、島が画面に入ってから hydrate させる指示は [[client:visible]] である。
- text: Astro の content collections の定義は、既定で [[src/content.config.ts]] に書く。
- text: Astro で、静的なサイトの一部のページだけを要求時に描くには、そのページで [[export const prerender = false]] と書く。
- question: サーバで HTML を描かず、ブラウザだけで島を描かせる client ディレクティブは [[]] である。
  choices: [client:load, client:idle, client:only, client:media]
  answer: client:only
- question: Astro 7 で、Vite が esbuild と Rollup に代えて使うバンドラは [[]] である。
  choices: [Rolldown, webpack, Turbopack, Parcel]
  answer: Rolldown
```

## 8. 小演習の案

1. `status` に `paused`（中断）を足し、バッジの色とスキーマ（zod の enum）と集計を直す。解答例は 3 ファイルの差分。
2. 用語の関係に存在しない slug を 1 つ書き、`pnpm build` がその slug とファイル名を出して止まることを確かめてから、直す。
3. `GalleryFilter.svelte` の `client:load` を `client:idle` に変え、`dist/` の JS の量と、Playwright の試験で初回の操作までの時間がどう変わるかを書く。
4. `/lab/ssr` に、要求ごとに変わる値（`Astro.request.headers` の `user-agent`）を出し、`build` 後の `dist/client` にそのページの HTML が無いことを確かめる。
5. `markRead` アクションに「章の slug が `chapters` に存在すること」の検証を足し、存在しない slug を送ると `error.code` が `BAD_REQUEST` になる試験を書く。

## 9. 前提と環境

- ツール: node 24・pnpm（入っている）、uv（入っている）。追加は無し。npm の依存は `pnpm install` で入る。Pagefind は npm の `pagefind` パッケージ（devDependency）で入れ、別の導入はしない。
- Playwright の Chromium は `uv run playwright install chromium` で入れる（ユーザーのホームのキャッシュ）。OS の依存ライブラリが足りなければ `playwright install-deps` は sudo が要るので、ユーザーが行う。
- RAM 7 GB: `astro build` は数百 MB で済む見込み【未確認】。サムネイル撮影でサーバの成果物を撮るときは、同時に起こすのは 1 個にする。`astro dev` と Wiki の実装 1 個の 2 つまで。
- **エージェントができること**: 依存の追加、実装、`dev`・`build`・`preview` の起動と停止、試験、サムネイルの撮影、解説とカードの原稿。
- **ユーザーが行うこと**: sudo の要る依存の導入、公開のデプロイの是非とその作業（Cloudflare など）、ブラウザでの見た目の最終確認。

## 10. セッション分割

| 順 | `<topic>` の候補 | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `astro-portal-skeleton` | 1.1 | 最初に単独 |
| 2 | `astro-portal-content` | 1.2 | 第 2 章の用語整備と並行できる（fixtures で進める） |
| 3 | `astro-portal-gallery` | 1.3 | 4 と並行できる |
| 4 | `astro-portal-wiki` | 1.5 | 3 と並行できる（触るのは `pages/wiki`・`pages/chapters`・`pages/search`） |
| 5 | `astro-portal-islands` | 1.4 | 3 の後（カードの部品を使う） |
| 6 | `astro-portal-ssr-actions` | 1.6 | 5 の後（`astro.config.mjs` と build の出力先を変える） |
| 7 | `astro-portal-lesson` | 解説・小演習・用語・カード | 6 の後 |

各セッションは自分の節の解説の下書き（`content/chapters/01-astro-portal/<節>.md`）まで書き、7 で通して整える。

## 11. 完了の定義

`src/Astro/portal/` で次がすべて成り立つ。

- `pnpm install --frozen-lockfile && pnpm check && pnpm build` が終了コード 0。`astro check` の error が 0 件。
- `pnpm test` が通る。少なくとも `relations.ts`（参照切れを全件まとめて返す、自己参照・重複の検出）、`showcase` の集計（達成度の割合）、URL の許可（`localhost` 以外を拒む）の試験がある。
- `test/fixtures/content/` に壊れた参照を 1 つ入れた版で `pnpm build` が 0 以外で終わる（試験の中で `PORTAL_CONTENT_DIR` を差し替えて確かめる）。
- `dist/client/pagefind/pagefind.js` が存在する。`dist/glossary/<slug>/index.html`（当初の `dist/client/wiki/` から読み替え）に `"@type":"DefinedTerm"` の JSON-LD がある（S011 で試験を足した）。
- ビルド後の内部リンクの切れが 0 件（`test/links.test.mjs` が `dist/client/**/*.html` の `href` を数える）。
- `pnpm preview` を起こし、`uv run pytest tests/` の Playwright の試験が通る: トップにカードが 1 枚以上、絞り込みで枚数が減る、`/search` で用語が 1 件以上出る、`/lab/actions` のフォーム送信で Cookie が付く、`/healthz` が `ok`。
- markdownlint が `content/chapters/01-astro-portal/` で警告 0 件。カードの検証の ERROR が 0 件（第 3 章の検証器）。

## 12. 他章との分担と依頼

- **第 0 章へ**: `content/showcase/` を 4 つ目の原稿として README 2.2 に足すこと。最小の CSS 変数の名前（`--color-bg` など）。ポート番号の割り当て表（ポータルは 4321）。
- **第 2 章へ**: 用語の frontmatter のスキーマ（関係の語彙の項目名）を確定したら、`src/content.config.ts` の zod スキーマと同じ形にする。スキーマの正典をどちらに置くか（第 2 章の JSON Schema から生成するか、この章の zod を正とするか）を決めてほしい。
- **第 3 章へ**: カードの検証器のコマンド名。
- **第 5・25 章へ**: クライアントだけの成果物は `src/islands/<slug>/` に置き、`registry.ts` に 1 行と `content/showcase/<slug>.yaml` を足す、という載せ方に従ってほしい。
- **第 15 章へ**: 見た目の作り込みは `global.css` と部品の `<style>` を差し替える形で。カードの DOM の構造（クラス名）はこの章が決める。
- **第 17 章へ**: 契約テストの結果を `spec/wiki/results/<framework>.json`（通ったレベル）に書き、ポータルがビルド時に読めるようにしてほしい。
- **第 21 章へ**: Cloudflare のアダプタへの切り替えと公開は第 21 章で扱う。

## 13. リスクと未決事項

- `glob()` の `base` にプロジェクトの外（`../../../content`）を指したときの監視（dev での再読み込み）と、`image()` の相対パスが外の場所で効くか【未確認】。効かなければ、サムネイルを `src/Astro/portal/src/assets/thumbs/` に置く案に切り替える。
- Astro 7 の Rust コンパイラと `compressHTML: 'jsx'` の既定で、要素間の空白が消える。日本語の文中の `<code>` の前後で崩れたら `{' '}` を入れる。
- React を混ぜると依存と JS の量が増える。混在の学習のために 1 個だけに留め、ギャラリー本体は Svelte と静的な HTML にする。
- 開発時だけの埋め込みは、別ポートのアプリを iframe に入れる。`X-Frame-Options` や CSP の `frame-ancestors` を出す実装（Django の既定など）は埋め込めないので、その場合はサムネイルとリンクに落とす。

ユーザーに聞くこと:

1. 「done（完成）」を誰が決めるか。案は、Wiki の実装は契約テストの結果で自動、それ以外は YAML の `status` を人かエージェントが書く。
2. 混在の題材は React でよいか（Vue や Solid でもよい）。
3. サムネイルの PNG を git にコミットするか（1 枚 100 KB 前後 × 数十枚）、ビルドのたびに撮るか。

## 14. 出典

確認日はすべて 2026-12-09。

- astro の版 7.4.14 と 7.x の公開日、engines（`npm view astro version`、`npm view astro time`、`npm view astro@7.4.14 engines`）: <https://www.npmjs.com/package/astro>
- @astrojs/svelte 9.1.6、@astrojs/react 7.1.9、@astrojs/node 11.1.15 と peer（`npm view`）: <https://www.npmjs.com/package/@astrojs/node>
- svelte 5.60.2、react 19.3.1、pagefind 1.6.0、three 0.187.0（`npm view`）: <https://www.npmjs.com/package/pagefind>
- Python の playwright 1.65.3: <https://pypi.org/project/playwright/>
- Astro 7 の発表（2026-06-22、Vite 8 と Rolldown、Rust コンパイラ、Sätteri）: <https://astro.build/blog/astro-7/>
- v7 への移行（`compressHTML` の既定、`astro:transitions` の定数の削除、`@astrojs/db` の削除）: <https://docs.astro.build/en/guides/upgrade-to/v7/>
- content collections（`src/content.config.ts`、`astro/loaders` の `glob`・`file`、`astro/zod`）: <https://docs.astro.build/en/guides/content-collections/>
- `reference()` の検証は `getEntry()`・`getEntries()` の実行時: <https://docs.astro.build/en/reference/modules/astro-content/>
- Actions（`src/actions/index.ts`、`defineAction`、フォームから呼ぶページは要求時レンダリング）: <https://docs.astro.build/en/guides/actions/>
- View Transitions（`<ClientRouter />`、`transition:name`・`transition:persist`）: <https://docs.astro.build/en/guides/view-transitions/>
- Pagefind（`--site`、1.5.0 からの Component UI）: <https://pagefind.app/docs/>
- schema.org の DefinedTerm（`inDefinedTermSet`、`termCode`）: <https://schema.org/DefinedTerm>
- 手本: GlobeMode の `src/Astro/review/`（astro 7.4.13、@astrojs/svelte 9.1.6）と ADR-0042（島は Svelte だけ、localStorage、iframe は `sandbox="allow-scripts"`、Playwright は Python）
- 【未確認】astro 7.4.14 の公開日（`npm view astro time.7.4.14` が値を返さなかった）、Pagefind 1.6.0 の変更点、`@astrojs/node` 11 の `mode: 'standalone'` が現行の名前であること、`astro build` の消費メモリ
