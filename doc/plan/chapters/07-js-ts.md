# 第 7 章 JS/TS のフレームワーク — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`seed.json`・契約テスト・lint の方針）、第 5 章（レンダリング方式の語彙）、第 6 章（SQLite のスキーマの解説）
- 見積もり: 節 6 個（フレームワーク 5 個とまとめ 1 個）、セッション 6 回

## 1. ねらい

1. 同じ「用語集 Wiki」を 5 つの JS/TS フレームワークで作り、ルーティング・データの読み込み・フォームの送信の書き方の違いを説明できる。
2. 各フレームワークが既定にしているレンダリング方式（第 5 章の SSR・ハイドレーション・RSC・MPA）を、実装と応答の HTML から言い当てられる。
3. 「サーバで動く関数を画面から呼ぶ」仕組み（フォームアクション、サーバアクション、Nitro の API、Web 標準の `Request`/`Response`、loader/action）の違いを比べられる。
4. CSRF 対策が「フレームワークが既定でやる」ものと「自分で書く」ものに分かれることを、実装で確かめる。
5. Node・Bun・Deno の違いと、pnpm・Vite・TypeScript の役割を、RAM 7 GB の手元で困らない程度に使える。

## 2. 範囲

やること。

- SvelteKit、Next.js、Nuxt の 3 つ（ユーザーの指定）と、「ほか」から Hono と React Router の 2 つ。どれも L0〜L2。
- ランタイム（Node 24 を基本、Hono だけ Bun と Deno でも動かす）、pnpm、TypeScript、Vite。
- 章のまとめ: 5 実装の比較表（行数、依存の数、`node_modules` の大きさ、ビルド時間、最大 RSS、既定のレンダリング方式、CSRF の扱い）。

やらないこと。

- Astro（第 1 章）。L3〜L5（第 14・16・23・24 章）。デプロイと Cloudflare（第 21 章。Hono の Workers 版のコードは第 21 章が作る）。
- 「ほか」で選ばなかったもの: SolidStart・Qwik・TanStack Start（React Router と役割が重なる。比較表のコラムで名前だけ触れる）、Fresh（島は第 1 章の Astro と重なる。Deno は Hono で扱う）、Elysia（Bun 専用。Hono の Bun 版で足りる）、Express・Fastify・NestJS（画面を持たない API 寄りで、第 6 章の API 設計と重なる）、htmx（第 12 章の Hotwire と第 5 章の hypermedia で扱う。この章では小演習 1 問だけ）。
- 選んだ理由: Hono は Web 標準の `Request`/`Response` だけで書け、同じコードを 3 ランタイムで動かせる（第 21 章の Workers にもつながる）。React Router は Next.js と同じ React を RSC なしの loader/action で書く対照になる。

## 3. 節立て

版は 2026-12-09 に `npm view <pkg> version` で確かめた。置き場はどれも `src/TypeScript/wiki-<framework>/`。

| 節 | 作るもの（置き場） | ならではの学び | 既定のレンダリング（第 5 章） | SQLite | 技術と版 |
| --- | --- | --- | --- | --- | --- |
| 7.1 SvelteKit | `wiki-sveltekit/` | `load` とフォームアクション（`use:enhance` の有無で JS なしでも動く） | SSR ＋ハイドレーション、以後 CSR | `node:sqlite`（`DatabaseSync`）を素の SQL で | `@sveltejs/kit` 3.5.2、svelte 5.60.2、`@sveltejs/adapter-node` 6.0.7、vite 8.4.2 |
| 7.2 Next.js | `wiki-nextjs/` | サーバコンポーネントとサーバアクション（App Router） | RSC ＋ SSR、`cacheComponents` は無効のまま | Drizzle ORM ＋ better-sqlite3 | next 16.5.1、react 19.3.1、drizzle-orm 0.45.4、better-sqlite3 13.2.0 |
| 7.3 Nuxt | `wiki-nuxt/` | Nitro（`server/api/`、`useFetch` で同じ型を画面と共有） | ユニバーサル（SSR ＋ハイドレーション） | `node:sqlite`（Nitro の `server/utils/db.ts` に 1 つ） | nuxt 4.7.1、vue 3.5.47、nitropack 2.14.0（Nitro v3 は使わない） |
| 7.4 Hono | `wiki-hono/` | Web 標準の API。同じ `app` を Node・Bun・Deno で起動 | MPA（`hono/jsx` のサーバ描画だけ） | 薄い差し替え口 `db.ts` を 3 つ: `node:sqlite`（Node・Deno）、`bun:sqlite`（Bun） | hono 5.0.0、`@hono/node-server` 2.1.11 |
| 7.5 React Router | `wiki-react-router/` | Framework Mode の `loader`/`action` とミドルウェア（v8 で既定） | SSR ＋ハイドレーション（RSC なし） | `node:sqlite` | react-router 8.5.3、`@react-router/dev` 8.5.3 |
| 7.6 まとめ | `content/chapters/07-js-ts/` | 5 実装の比較表、解説、カード、演習 | — | — | — |

共通の版: node 24.23.0（`node:sqlite` を読み込んでも警告が出ないことを手元で確認）、pnpm 12.16.1、bun 1.4.4、deno 2.9.6、typescript 6.0.3。

直近の大きな変更（各節の README の冒頭に書く）。

- SvelteKit 3（2026-10-01）: `svelte.config.js` を廃止し設定は `vite.config.ts` の `sveltekit()` へ。`$lib` → `#lib`（`package.json` の `imports`）、`$app/stores` 廃止（`$app/state`）、`$app/environment` → `$app/env`。`csrf.checkOrigin` の設定が消えた。リモート関数はまだ実験的なので使わない。
- Next.js 16（2025-10）: `middleware.ts` → `proxy.ts`、Turbopack が既定。16.4 で Cache Components が次の 17 で既定になると予告、16.5（2026-12-02）はビルドの高速化が中心。
- Nuxt 4（2025-07）: ソースが `app/` の下へ。4.7 で Nitro v3 を実験的に選べる（Nitro v3 は RC。Nuxt 5 は Nitro v3 と同時）。
- Hono 5（2026-12-08、前日）: ESM のみ、Node 22.12 以上、`c.req.json()` が `unknown`、署名つき Cookie の形式変更、ランタイムのアダプタが `@hono/*` に分離、`hono/handler`（実験的）。
- React Router 8（2026-06-17）: ESM のみ、Node 22.22 以上、ミドルウェアが既定、`meta` などの `data` → `loaderData`。
- TypeScript: npm の latest は 7.0.2（Go 製）だが、SvelteKit 3 の peer は `^6.0.0 || ^7.1.0` で 7.0 を受けない。**章内は typescript `~6.0.3` に揃える**。

## 4. 共通お題との関係

- 5 実装とも L0〜L2。完了条件は第 0 章の契約テストを `BASE_URL` を変えて当て、通ること。
- `seed.json` は `spec/wiki/seed.json` を読む。DB ファイルは各アプリの `data/wiki.sqlite`（gitignore）。初回起動時に無ければ作って `seed.json` を入れる。スキーマは第 0 章の SQL をそのまま写す（ORM を使う Next.js も、Drizzle のスキーマを契約の SQL に合わせ、`drizzle-kit` の生成物で上書きしない）。
- HTML と JSON の両方: JSON の道は SvelteKit `+server.ts`、Next.js `app/api/**/route.ts`、Nuxt `server/api/`、Hono の `app.get`、React Router はリソースルート。パスは第 0 章の OpenAPI に従う。
- CSRF（L2）の扱いを節ごとに README に書く。SvelteKit は既定の Origin 検査（3 での残り方を確かめる【未確認】）、Next.js はサーバアクションの Origin/Host 照合、Nuxt は `server/middleware/` で `Origin` と `Sec-Fetch-Site` を自前で検査、Hono は `hono/csrf`、React Router はミドルウェアで自前。JSON の書き込み口にも同じ検査を当てる。
- ポートは固定する: SvelteKit 3071、Next.js 3072、Nuxt 3073、Hono 3074（Bun 3174、Deno 3274）、React Router 3075。`PORT` で上書きできる。
- 画面の CSS は第 0 章の最小の共通 CSS を写す。外部 CDN は使わない。右下にフレームワーク名と版（`package.json` から読む）。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| Wiki × SvelteKit | load とフォームアクションで作る用語集。JS を切っても検索と編集が動く | 用語の詳細と編集フォーム |
| Wiki × Next.js | サーバコンポーネントで読み、サーバアクションで書く用語集。React 19 と App Router | 一覧と検索結果 |
| Wiki × Nuxt | Nitro の API と useFetch で作る用語集。画面と API が同じ型を共有する | 詳細の上位・下位リンク |
| Wiki × Hono | Web 標準の Request と Response だけで書いた用語集を Node・Bun・Deno で動かす | 一覧と右下の 3 ランタイム表示 |
| Wiki × React Router | loader と action で作る React の用語集。RSC を使わない React の書き方 | 編集のエラー表示 |
| JS/TS 5 実装の比較 | 同じお題の 5 実装を行数・依存・ビルド時間・メモリで並べた表 | 比較表 |

島の案: 比較表を並べ替えられる島（Astro の島で、データは `content/chapters/07-js-ts/compare.json`）。

## 6. 用語の候補

slug と日本語名（34 個）。

`sveltekit` SvelteKit、`svelte-runes` ルーン、`load-function` load 関数、`form-action` フォームアクション、`progressive-enhancement` プログレッシブエンハンスメント、`nextjs` Next.js、`app-router` App Router、`react-server-components` React サーバコンポーネント、`server-action` サーバアクション、`cache-components` Cache Components、`turbopack` Turbopack、`nuxt` Nuxt、`nitro` Nitro、`h3` h3、`universal-rendering` ユニバーサルレンダリング、`use-fetch` useFetch、`hono` Hono、`web-standard-api` Web 標準 API、`fetch-api` Fetch API、`jsx` JSX、`react-router` React Router、`loader-action` loader と action、`middleware` ミドルウェア、`hydration` ハイドレーション、`nodejs` Node.js、`bun` Bun、`deno` Deno、`pnpm` pnpm、`content-addressable-store` 内容アドレスのストア、`vite` Vite、`rolldown` Rolldown、`typescript` TypeScript、`esm` ES モジュール、`orm` ORM（第 6 章と共有）、`drizzle-orm` Drizzle ORM。

関係の例。

- `server-action` 上位 `react-server-components`、関連 `form-action`
- `form-action` 前提 `progressive-enhancement`
- `nitro` 下位 `h3`、関連 `nuxt`
- `hono` 前提 `web-standard-api`、関連 `bun`・`deno`・`nodejs`
- `react-router` 代替 `nextjs`、関連 `loader-action`

## 7. Anki のカードの例

目標 40 枚（節ごとに 6〜7 枚、まとめ 6 枚）。

```yaml
- kind: cloze
  text: 'SvelteKit 3 では、設定を svelte.config.js ではなく [[vite.config.ts]] の sveltekit() に渡す。'
- kind: cloze
  text: 'Next.js 16 で middleware.ts は [[proxy.ts]] に名前が変わった。'
- kind: cloze
  text: 'Nuxt のサーバ側の土台は [[Nitro]] で、server/api/ のファイルが API になる。'
- kind: cloze-choice
  question: 'Hono のハンドラは Web 標準の Request を受け取り [[]] を返す。'
  choices: ['Response', 'ServerResponse', 'IncomingMessage', 'Buffer']
  answer: 'Response'
- kind: cloze-choice
  question: 'React Router v8 の Framework Mode で、POST を受けるルートの関数は [[]] である。'
  choices: ['action', 'loader', 'meta', 'handle']
  answer: 'action'
```

## 8. 小演習の案

1. SvelteKit: 編集フォームから `use:enhance` を外し、ブラウザの JS を切っても作成・更新が動くことを確かめる（解答: 差分 1 行と、応答が 303 で戻ることの確認）。
2. Next.js: 用語の詳細ページに `'use cache'` と `cacheComponents: true` を入れ、更新後に `revalidateTag` で古い表示が消えることを確かめる。
3. Nuxt: `server/api/terms/[slug].get.ts` に `defineCachedEventHandler` を使い、更新時にキャッシュを消す。
4. Hono: 検索の結果を htmx（手元に置いた 1 ファイル）で部分更新に変え、`HX-Request` の有無で全体と断片を返し分ける。
5. まとめ: 同じ検索の要求を 5 実装に当て、応答の HTML に含まれる `<script>` の数と大きさを数えて、第 5 章の方式と結びつける。

## 9. 前提と環境

要るもの: node 24、pnpm、bun、deno（どれも手元にある。版は mise に固定する。入れ方は第 0 章の `mise.toml`）。

**RAM 7 GB での注意**（作業時の空きは約 4 GB だった）。

- 各アプリは独立した pnpm のプロジェクトにする（ルートに pnpm workspace を作らない。GlobeMode の「自分のディレクトリの外を変えない」に倣う）。`node_modules` は各アプリに置くが、pnpm のストアからのハードリンクなので実体は共有される。**worktree とストアは同じファイルシステム（WSL の ext4。`/mnt/c` は不可）に置く**。違うとコピーになり容量が増える。
- 起動しておくサーバは同時に 2 つまで。契約テストは 1 実装ずつ当てる。`next dev` と `nuxt dev` を同時に上げない。
- ビルドは 1 つずつ。Next.js と Nuxt のビルドは `NODE_OPTIONS=--max-old-space-size=2048` を付け、`/usr/bin/time -v pnpm build` の最大 RSS を README に記録する（比較表に使う）。2.5 GB を超えたら報告する。
- 並行セッションは 2 つまで、かつ Next.js と Nuxt を同時にしない。
- better-sqlite3 はネイティブのビルドがある。pnpm は既定で build script を止めるので `pnpm approve-builds better-sqlite3` で許可し、その記録（`pnpm-workspace.yaml` の設定）をコミットする。ほかの節は組み込みの SQLite（`node:sqlite`・`bun:sqlite`）でネイティブのビルドを避ける。
- `.gitignore` に `node_modules/`、`.svelte-kit/`、`.next/`、`.nuxt/`、`.output/`、`build/`、`data/*.sqlite`。

**エージェントができること**: 雛形の生成（`pnpm dlx sv create`、`pnpm create next-app`、`pnpm create nuxt`、`pnpm create hono`、`pnpm create react-router`。対話は `--no-*` やオプションで抑え、抑えられなければ手で最小の構成を書く）、依存の追加、起動、契約テスト、計測、文書。

**ユーザーが行うこと**: なし（sudo・クラウド・課金は不要）。Vercel・Cloudflare へのデプロイは扱わない。

各節の手順の骨組み（例は SvelteKit）。

```bash
cd src/TypeScript/wiki-sveltekit
pnpm install
pnpm dev --port 3071            # 開発
pnpm build && PORT=3071 node build   # 本番相当
BASE_URL=http://127.0.0.1:3071 <第 0 章の契約テストのコマンド>
pnpm check                      # 型検査 + lint + 整形の検査
```

## 10. セッション分割

| 順 | `<topic>` | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `js-sveltekit` | 7.1。README の 6.1 の「縦に 1 本」の候補（軽く、JS なしでも動く） | 第 0 章の契約テストが確定してから |
| 2 | `js-hono` | 7.4。3 ランタイムの起動スクリプト `pnpm start:node` / `start:bun` / `start:deno` | 1 のあと。3 と並行可 |
| 3 | `js-nextjs` | 7.2 | 2 と並行可。4 とは並行しない |
| 4 | `js-nuxt` | 7.3 | 2・5 と並行可 |
| 5 | `js-react-router` | 7.5 | 4 と並行可 |
| 6 | `js-chapter` | 7.6。比較表、解説、用語、カード、演習、ポータルのカード | 1〜5 のあと |

各セッションは自分の `src/TypeScript/wiki-<framework>/` の外を変えない。用語とカードの原稿は 6 でまとめて足す（1〜5 は各 README に候補を書いておく）。

## 11. 完了の定義

各節（7.1〜7.5）。

- `pnpm install --frozen-lockfile` が通り、`pnpm-lock.yaml` をコミットしている。
- `pnpm build` が通り、本番の起動で `curl -fsS 127.0.0.1:<port>/healthz` が成功する。
- 第 0 章の契約テスト（L0〜L2）が全件通る。Hono は Node・Bun・Deno の 3 つとも通る。
- `pnpm check`（型検査: `svelte-check` / `tsc --noEmit` / `nuxi typecheck`・lint・整形）がエラー 0 件。
- JS を切った（`javaScriptEnabled: false`）Playwright で作成が通る（SvelteKit・Hono・React Router だけ。Next.js と Nuxt は結果を README に記録するだけ）。
- README に、起動・検査の手順、依存の表（名前 / 版 / ライセンス / 出典 URL / 確認日）、CSRF の扱い、ビルドの最大 RSS がある。依存は MIT・Apache-2.0・BSD・ISC だけ。
- サムネイルが生成される（第 1 章の仕組み）。

まとめ（7.6）: `compare.json` に 5 実装の全項目が埋まる。ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カードの検証の ERROR が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: 契約テストの起動の仕方（`BASE_URL` を受けること）、CSRF の検査を契約テストに含めるか（`Origin` が違う POST を 403 にする、など）、lint・整形の道具（Biome か ESLint ＋ Prettier か）の方針、ポート番号の割り当て表（この章は 3071〜3075 を希望）。
- 第 5 章へ: 方式の語彙（SSR、ハイドレーション、RSC、MPA、ユニバーサル）をこの章の表の列名に使う。各フレームワークの「既定」の判定はこの章が実装で確かめて返す。
- 第 6 章へ: Drizzle（Next.js）と素の SQL（他 4 つ）の対比を ORM の解説の例に使ってよい。
- 第 13 章へ: CSRF の扱いの違い（既定でやる / 自前）の表を渡す。
- 第 14・16 章へ: L3・L4 の代表候補として SvelteKit（フォーム）と Hono（Web 標準の WebSocket・SSE）を挙げる。
- 第 21 章へ: Hono の `app` は Workers でも動く形にしておく（ランタイム依存は `db.ts` と起動ファイルだけ）。D1 版は第 21 章が作る。
- 第 26 章へ: `compare.json` の形を共有し、他言語の実装も同じ列で測れるようにする。

## 13. リスクと未決事項

- Hono 5.0.0 は調査の前日（2026-12-08）に出た。周辺（`@hono/node-server` など）の追随が遅れたら 4.x に留め、README に理由を書く。
- SvelteKit 3 で `csrf.checkOrigin` の設定が消えた後の既定の Origin 検査の扱いは【未確認】。7.1 の最初に公式文書で確かめる。
- TypeScript 7 は peer の制約で使えない（SvelteKit）。7.1 が安定したら比較表の列に `tsgo` の型検査時間を足す案。
- `node:sqlite` の Node 24 での安定度（Stability の段階）は【未確認】（Node 25.7 で RC になった）。読み込みで警告が出ないことは手元で確かめた。
- Nuxt の Nitro v3 と Next.js の Cache Components は「次の既定」なので、旧い書き方を教えることにならないか、各 README に移行の注記を書く。

ユーザーに聞くこと。

1. 「ほか」は Hono と React Router の 2 つでよいか（追加の候補は TanStack Start か Fastify）。
2. Hono を Node・Bun・Deno の 3 つで動かす（契約テストを 3 回当てる）ことを完了条件に入れてよいか。
3. lint・整形を章内で 1 つの道具（Biome）に揃えるか、各フレームワークの雛形の既定（ESLint ＋ Prettier）に従うか。

## 14. 出典

確認日はすべて 2026-12-09。

- npm のレジストリ（`npm view <pkg> version` と `dist-tags`）: <https://www.npmjs.com/package/@sveltejs/kit>、<https://www.npmjs.com/package/next>、<https://www.npmjs.com/package/nuxt>、<https://www.npmjs.com/package/hono>、<https://www.npmjs.com/package/react-router>、<https://www.npmjs.com/package/typescript>、<https://www.npmjs.com/package/vite>、<https://www.npmjs.com/package/drizzle-orm>、<https://www.npmjs.com/package/better-sqlite3>
- SvelteKit 3 への移行: <https://svelte.dev/docs/kit/migrating-to-sveltekit-3>
- SvelteKit 3 の RC: <https://svelte.dev/blog/sveltekit-3-release-candidate>
- Next.js 16: <https://nextjs.org/blog/next-16>
- Next.js 16.5: <https://nextjs.org/blog/next-16-5>（本文は未読。検索の要約による）
- Nuxt 4: <https://nuxt.com/blog/v4>、Nuxt 4.7 のリリース: <https://github.com/nuxt/nuxt/releases>（Nitro v3 の扱いは検索の要約による）
- Hono v5.0.0: <https://github.com/honojs/hono/releases/tag/v5.0.0>
- React Router v8: <https://remix.run/blog/react-router-v8>、<https://reactrouter.com/upgrading/v7>
- Node.js の `node:sqlite`: <https://nodejs.org/api/sqlite.html>（Node 24 での安定度は【未確認】）
- 手元の版: `node -v`、`pnpm -v`、`bun -v`、`deno -v`、`free -g`（2026-12-09）
