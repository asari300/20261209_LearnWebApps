# 第 5 章 ブラウザとレンダリング方式 — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`spec/wiki/seed.json`、検索の意味）、第 1 章（ポータルと島の載せ方）、第 2 章（用語の slug）、第 3 章（カードの記法と検証）
- 見積もり: 節 6 個、セッション 5 回

## 1. ねらい

- MPA・SPA・SSR・SSG・ISR・ストリーミング SSR・RSC・島・resumability・hypermedia・サーバ駆動を、「HTML をどこで・いつ作るか」と「ブラウザに何の JS を送るか」の 2 軸で説明できる。
- 第 7〜12 章のどのフレームワークがどの方式に当たり、既定と切り替えの手段が何かを対応表で引ける。
- パースからペイントまで、イベントループ、ハイドレーション、シグナルが、方式の違いとしてどこに現れるかを示せる。
- ES Modules、Web Components、Service Worker、ブラウザのストレージ、Vite のバンドルを、フレームワークを使わずに小さく動かせる。
- 同じ「用語の一覧と検索」を方式ごとに作り、JS の量・JS 無しで動くか・通信の回数を機械で比べられる。

## 2. 範囲

やること:

- 方式の地図と対応表（3 節の 5.1）。
- 同じ画面を方式ごとに作る島とページ（5.2、5.3）。
- ブラウザの仕組みの小さな実演（5.4）と、Web 標準の素の実装（5.5）。
- 比較の行列（JS のバイト数、JS 無しで動くか、要求の回数）を Playwright で自動で作る（5.6）。

やらないこと:

- Core Web Vitals（第 15 章）と、性能の測定・負荷試験・全実装の比較表（第 26 章）。ここで数えるのは「送った JS のバイト数」と「要求の回数」だけで、時間は測らない。
- フレームワークごとの実装（第 7〜12 章）。Next.js の RSC、Rails の Hotwire、Phoenix の LiveView は対応表と解説だけにし、動く例は各章の実装へリンクする。
- WebSocket・SSE の仕組み（第 16 章）。RSC の脆弱性の詳しい事例（第 13 章）。

## 3. 節立て

版はすべて 2026-12-09 に確認（出典は 14 節）。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 5.1 方式の地図 | 解説 `content/chapters/05-rendering/01-map.md`、対応表（下の表）、方式の関係図（Mermaid） | 2 軸での分類、各方式の利点と代償 | 文書のみ |
| 5.2 静的と島 | ポータル内のページ `src/Astro/portal/src/pages/rendering/{ssg,islands,spa,wc,signals}.astro` と島 `src/Astro/portal/src/components/rendering/` | SSG、島（`client:load`・`client:visible`）、SPA（`client:only`）、Web Components、シグナル | astro 7.4.14、@astrojs/preact 6.1.6、preact 11.3.0、@preact/signals 2.11.4 |
| 5.3 サーバで描く | 別の Astro アプリ `src/Astro/rendering-lab/` のページ `src/pages/{mpa,ssr,stream,server-island,htmx}.astro` と断片の API `src/pages/api/terms.{json,html}.ts` | MPA（`<form method="get">`）、オンデマンド SSR、ストリーミング、サーバの島（`server:defer`）、hypermedia | astro 7.4.14、@astrojs/node 11.1.15、htmx.org 2.0.11（4.0.2 は `next` タグ） |
| 5.4 ブラウザの仕組み | 島 `EventLoop.tsx`（同期・マイクロタスク・タスクの順を記録）、`HydrationMismatch.tsx`、lab の `view-transition.astro` | パース→スタイル→レイアウト→ペイント、イベントループ、ハイドレーションとその不一致、View Transitions | 同上。文書間の View Transitions は Chrome 126・Safari 18.2 から、Firefox は未対応 |
| 5.5 Web 標準とビルド | lab の `public/sw.js`（用語 JSON をキャッシュ）、`public/manifest.webmanifest`、最近の検索語を `localStorage` に保存、`import()` で検索索引を分割 | ES Modules、Service Worker と PWA、ストレージ（localStorage・IndexedDB・Cache Storage）、Vite のチャンク分割 | vite 8.4.2（Astro 7 に内蔵） |
| 5.6 比較の行列 | `src/Astro/rendering-lab/tests/*.spec.ts`、期待値 `tests/matrix.expected.json`、出力 `tests/matrix.result.json`、ポータルの比較表のページ | 方式の違いを数で確かめる | @playwright/test 1.65.2（Chromium のみ） |

置き場所の決め方: 静的に配れる方式（SSG・島・SPA・Web Components・シグナル）はポータルに置く。サーバが要る方式（MPA・SSR・ストリーミング・サーバの島・htmx・Service Worker の検証）は `rendering-lab` に分け、`@astrojs/node` の standalone で手元だけで動かす。ポータルはこの lab のスクリーンショットと起動手順を載せる。

### 3.1 フレームワークと方式の対応表（5.1 の中身の骨子）

| フレームワーク | 既定の方式 | 切り替えられる方式 | 章 |
| --- | --- | --- | --- |
| Astro | SSG ＋島 | オンデマンド SSR、サーバの島（`server:defer`）、ClientRouter での SPA 風の遷移 | 1・5 |
| SvelteKit | SSR ＋ハイドレーション | ページごとに `prerender`（SSG）、`csr = false`（MPA）、`ssr = false`（SPA）。Svelte 5 の runes はシグナル | 7 |
| Next.js | RSC ＋ストリーミング SSR（App Router） | Cache Components で部分的な事前描画（PPR）、`use cache`、ISR 相当の再検証、`output: 'export'`（SSG） | 7 |
| Nuxt | SSR ＋ハイドレーション（universal） | `routeRules` で SSG・SWR/ISR・SPA、サーバコンポーネント（`<NuxtIsland>`） | 7 |
| FastAPI | JSON API（SPA の裏側） | Jinja2 で MPA、htmx | 8 |
| Flask・Django | MPA（テンプレート） | htmx、JSON API ＋ SPA | 8 |
| axum・actix-web・Rocket | API か MPA（テンプレートは別クレート） | htmx | 9 |
| Loco | MPA（サーバのビュー）と API | htmx | 9 |
| Topcoat | MPA（サーバで描く。crates.io の説明は "server-rendered apps"） | 【未確認】島や部分更新の機能 | 9 |
| net/http | MPA（`html/template`）か API | htmx | 10 |
| Laravel（PHP） | MPA（Blade） | Livewire（サーバ駆動）、Inertia（SPA 風） | 11 |
| Laravel Go・Laravel Rust | 【未確認】第 11 章の調査に従う | 【未確認】 | 11 |
| Rails | MPA ＋ Hotwire（Turbo Drive・Frames・Streams） | Turbo Streams でサーバ駆動の部分更新 | 12 |
| Phoenix | LiveView（サーバ駆動。常時接続で差分を送る） | 通常のコントローラで MPA | 12 |
| 参考: Qwik | SSR ＋ resumability（ハイドレーションをしない） | 2.0 は RC（`@qwik.dev/core` 2.0.0-rc.6） | 5（解説のみ） |

各行の「切り替えられる方式」の根拠は、第 7〜12 章の担当が公式の文書で確かめて更新する（12 節の依頼）。

## 4. 共通お題との関係

- 共通お題のうち **L1 の「一覧と検索」の画面だけ**を、方式ごとに作り直す。詳細・編集・ログインは作らない。
- データは `spec/wiki/seed.json` を読む。検索は第 0 章が決める意味（名称・読み・別名の部分一致を想定）に合わせ、各方式で同じ関数 `src/Astro/rendering-lab/src/lib/search.ts` を使う（ポータル側は同じファイルを相対の import で共有するか、第 1 章の決めた共有の場所に置く）。
- 画面の契約: `input[name=q]` に語を入れると、`ul[data-testid=results] > li` に結果が並び、各 `li` は用語の slug を `data-slug` に持つ。全方式で同じ。これで 5.6 のテストが方式に依らず書ける。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| レンダリング方式の地図 | HTML をどこで・いつ作るかと、送る JS の量の 2 軸で、14 のフレームワークを並べた地図。 | 2 軸の図 |
| 同じ検索を 10 通りに | 用語の一覧と検索を SSG・島・SPA・SSR・htmx などで作り、JS の量と JS 無しの動作を比べる。 | 比較の行列の表 |
| イベントループの実演 | ボタンを押すと、同期・マイクロタスク・タスクの実行順が記録される。予想してから押す。 | 記録の列 |
| オフラインで検索 | Service Worker が用語の JSON をキャッシュし、回線を切っても検索が動くことを確かめる。 | オフライン表示の画面 |

島にするもの: `SearchIsland.tsx`（Preact）、`SearchSignals.tsx`（シグナル版）、`term-search`（Web Components の素の版）、`EventLoop.tsx`。どれも 4 節の画面の契約に従う。

## 6. 用語の候補

`multi-page-application` MPA、`single-page-application` SPA、`server-side-rendering` サーバサイドレンダリング、`static-site-generation` 静的サイト生成、`incremental-static-regeneration` ISR、`streaming-ssr` ストリーミング SSR、`react-server-components` React Server Components、`partial-prerendering` 部分的な事前描画、`islands-architecture` 島アーキテクチャ、`server-islands` サーバの島、`resumability` 再開可能性、`hydration` ハイドレーション、`partial-hydration` 部分ハイドレーション、`hydration-mismatch` ハイドレーションの不一致、`hypermedia` ハイパーメディア、`htmx` htmx、`server-driven-ui` サーバ駆動 UI、`liveview` LiveView、`hotwire` Hotwire、`progressive-enhancement` プログレッシブエンハンスメント、`critical-rendering-path` クリティカルレンダリングパス、`dom` DOM、`cssom` CSSOM、`layout` レイアウト、`paint` ペイント、`event-loop` イベントループ、`microtask` マイクロタスク、`signals` シグナル、`virtual-dom` 仮想 DOM、`es-modules` ES Modules、`web-components` Web Components、`shadow-dom` Shadow DOM、`service-worker` Service Worker、`progressive-web-app` PWA、`web-storage` Web Storage、`indexeddb` IndexedDB、`view-transitions` View Transitions、`bundler` バンドラ、`code-splitting` コード分割、`vite` Vite。

関係の例:

- `server-side-rendering` は `hydration` を前提（SSR の後にブラウザで動かすには要る）。
- `resumability` は `hydration` の代替。
- `islands-architecture` は `partial-hydration` の上位。
- `react-server-components` は `streaming-ssr` と関連。
- `htmx` は `hypermedia` の下位、`progressive-enhancement` と関連。

## 7. Anki のカードの例

目標: 穴埋め 30 枚、穴埋め選択 15 枚。id の接頭辞は第 3 章の決めに従う（ここでは仮に `C05-`）。

```yaml
- id: C05-001
  field: レンダリング方式
  importance: A
  topics: [ハイドレーション]
  text: サーバで作った HTML にブラウザ側でイベントと状態を結び付け直す処理を[[ハイドレーション]]という。
- id: C05-002
  field: ブラウザの仕組み
  importance: A
  topics: [イベントループ]
  text: Promise の then に渡した関数は、setTimeout の関数より先に[[マイクロタスク]]キューから実行される。
- id: C05-003
  field: レンダリング方式
  importance: B
  topics: [resumability]
  text: Qwik は状態を HTML に直列化し、ハイドレーションをせずに処理を再開する。この性質を[[resumability]]という。
```

```yaml
- id: C05-101
  field: レンダリング方式
  importance: A
  topics: [島]
  question: Astro で、ページの描画を待たせずにサーバで遅れて描く部品を指定するディレクティブは[[]]である。
  choices: ["server:defer", "client:load", "client:only", "is:inline"]
  answer: 1
  explanation: server:defer はサーバの島。client 系はブラウザ側の島を指定する。
- id: C05-102
  field: Web 標準
  importance: B
  topics: [Service Worker]
  question: Service Worker がネットワークへの要求を横取りするときに受け取るイベントは[[]]である。
  choices: [install, activate, fetch, message]
  answer: 3
  explanation: fetch イベントで respondWith を呼ぶと、キャッシュから応答できる。
```

## 8. 小演習の案

1. `ssr.astro` の検索結果に件数を足す。JS のバイト数が 0 のままであることを `matrix.result.json` で確かめる。
2. htmx 版の `hx-trigger` を `keyup changed delay:300ms` に変え、Playwright で要求の回数が減ったことを確かめる。発展として htmx を 4 系（`htmx.org@4`）に差し替え、壊れる所を記録する。
3. `EventLoop.tsx` に `queueMicrotask` と `requestAnimationFrame` を足し、実行順を予想してから記録と比べる。
4. `SearchIsland` の `client:load` を `client:visible` に変え、初回の要求の回数がどう変わるかを行列で確かめる。
5. `sw.js` の方針を cache-first から stale-while-revalidate に変え、オフラインのテストが通り続けることを確かめる。

各問の解答例は `content/chapters/05-rendering/exercises/` に差分で置く。

## 9. 前提と環境

- 要るもの: node 24、pnpm（どちらも既にある）。`pnpm install` で astro・preact・htmx.org・@playwright/test を入れる。版は 3 節の表で固定し、`pnpm-lock.yaml` を入れる。
- Playwright のブラウザ: `pnpm exec playwright install chromium`（sudo は要らない）。`--with-deps` は sudo が要るので使わない。足りない共有ライブラリがあれば、ユーザーが `sudo pnpm exec playwright install-deps chromium` を行う。
- RAM 7 GB: 同時に動かすのは `rendering-lab` の preview 1 個と Chromium 1 個まで。Playwright は `workers: 1`。ポータルのビルドと lab のテストを並行しない。
- **エージェントができること**: コード、テスト、解説、カード、ローカルでのビルドとテスト、スクリーンショットの撮影。
- **ユーザーが行うこと**: Playwright の OS 依存ライブラリの導入（sudo）、Firefox・Safari での View Transitions の見た目の確認（実機）、PWA のインストールの確認（ブラウザの UI 操作）。クラウドへの配置は無し。

## 10. セッション分割

| 順 | `<topic>` の候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `rendering-map` | 5.1 の解説と対応表、用語 20〜40 語 | 第 1・2 章の後ならいつでも |
| 2 | `rendering-islands` | 5.2（ポータル内の 5 ページと島） | 3 と並行できる |
| 3 | `rendering-lab` | 5.3 の lab を新設、`search.ts`、Playwright の土台と 5.6 の行列 | 2 と並行できる |
| 4 | `rendering-browser` | 5.4 と 5.5（イベントループ、ハイドレーション、View Transitions、Service Worker、ストレージ、コード分割） | 3 の後 |
| 5 | `rendering-cards` | 小演習と解答例、Anki、ポータルのカードと比較表、解き直しの裁定 | 1〜4 の後 |

## 11. 完了の定義

- `pnpm --dir src/Astro/portal build` と `pnpm --dir src/Astro/rendering-lab build` が通る。リンク切れと用語の参照切れが 0 件（第 1 章の検査）。
- `pnpm --dir src/Astro/rendering-lab exec playwright test` が通る。テストは次を確かめる。
  - 全方式で、`seed.json` の先頭の用語の名称で検索すると、その slug の `li` が出る。
  - `javaScriptEnabled: false` の文脈で、`matrix.expected.json` の `worksWithoutJs` と結果が一致する（MPA・SSR・ストリーミング・SSG の一覧・htmx は true、SPA・島の検索は false を想定）。
  - 各ページで読み込んだ `script` の合計バイト数を `matrix.result.json` に書き、MPA・SSR・SSG は 0 バイトであること。
  - `EventLoop` の記録が `sync, microtask, task` の順であること。
  - Service Worker の登録後に `context.setOffline(true)` にしても検索が結果を返すこと。
- lint と整形（第 0 章の規約）が通る。カードの検証で ERROR が 0 件、解き直しの食い違いが裁定済み。
- 3.1 の対応表で【未確認】の行に、確かめた章と日付が入っているか、【未確認】のままである理由が書いてある。

## 12. 他章との分担と依頼

- 第 0 章へ: `seed.json` の置き場所と形、検索の意味（どの欄を部分一致で見るか）を決めてほしい。
- 第 1 章へ: ポータルは静的出力のままでよいか、Preact の統合を入れてよいか、`src/Astro/rendering-lab/` を 2 つ目の Astro アプリとして置いてよいかを決めてほしい。カードのメタデータの形を受け取る。
- 第 7〜12 章へ: 3.1 の対応表の自章の行を、公式の文書で確かめて更新してほしい。第 7 章は Next.js 実装に RSC とストリーミングが見える経路（遅いデータを `Suspense` で待つ一覧）を 1 つ用意し、この章からリンクさせてほしい。第 11 章は Laravel Go・Rust の方式を埋めてほしい。
- 第 13 章へ: RSC の重大な脆弱性（CVE-2025-55182、2025-12）を事例に使うなら、この章の RSC の解説からリンクする。
- 第 15・26 章へ: `matrix.result.json`（JS のバイト数と要求の回数）を比較表の入力として使えるようにする。時間の測定はしない。
- 第 16 章へ: LiveView と Turbo Streams の通信路（WebSocket）の解説を受け持ってほしい。
- 第 17 章へ: Playwright の導入と CI の設定はそちらに合わせる。それまでは lab に最小の `playwright.config.ts` を置く。

## 13. リスクと未決事項

- htmx は 2 系が npm の `latest`、4.0 は 2026-08-28 に出たが `next` タグにある。2 系で作り、4 系は演習にする。将来 `latest` が 4 に移ると記述が古くなる。
- Qwik 2.0 は RC。動く例を作ると、正式版で壊れるおそれがある。解説のみとし、作るかはユーザーに聞く。
- 文書間の View Transitions は Firefox で未対応（web-features で Limited availability）。テストは Chromium のみで、Firefox の挙動は解説に書く。
- React の RSC は React 19 で安定と書かれているが、バンドラ向けの API は semver に従わない。この章では RSC を自作しない。
- TC39 の Signals 提案は Stage 1。標準ではなく、各ライブラリの実装として教える。

ユーザーに聞くこと:

1. Qwik（resumability）の動く例を `src/TypeScript/render-qwik/` に作るか、解説だけにするか。
2. htmx は 2 系を主、4 系を演習とする方針でよいか。
3. サーバが要る方式の lab は手元専用とし、ポータルにはスクリーンショットと起動手順だけを載せる形でよいか。

## 14. 出典

確認日はすべて 2026-12-09。

- npm レジストリ（`npm view <pkg> version dist-tags`）: astro 7.4.14、@astrojs/node 11.1.15、@astrojs/preact 6.1.6、preact 11.3.0、@preact/signals 2.11.4、react 19.3.1、next 16.5.1、htmx.org 2.0.11（next 4.0.2）、@qwik.dev/core 2.0.0-rc.6、@builder.io/qwik 1.20.5、vite 8.4.2、@sveltejs/kit 3.5.2、svelte 5.60.2、nuxt 4.7.1、@hotwired/turbo 8.0.23、@playwright/test 1.65.2 — <https://www.npmjs.com/>
- crates.io API: topcoat 0.12.1、loco-rs 1.4.0、axum 0.8.9 — <https://crates.io/api/v1/crates/topcoat>
- hex.pm API: phoenix_live_view 1.2.16 — <https://hex.pm/packages/phoenix_live_view>
- htmx 4.0.0 の公開: <https://four.htmx.org/announcements/2026-08-28-htmx-4.0.0-is-released>
- 文書間の View Transitions の対応状況: <https://web-platform-dx.github.io/web-features-explorer/features/cross-document-view-transitions>
- 同一文書の View Transitions が Baseline に: <https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available>
- React Server Components の安定性: <https://react.dev/reference/rsc/server-components>
- RSC の脆弱性 CVE-2025-55182: <https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components>
- Next.js の Cache Components と PPR: <https://nextjs.org/docs/app/api-reference/config/next-config-js/cacheComponents>
- Astro 7 の公開: <https://astro.build/blog/astro-7/>、サーバの島: <https://docs.astro.build/en/guides/server-islands/>
- Qwik 2 への移行: <https://next.qwik.dev/docs/upgrade/>（2.0 RC の時期は二次情報のみ。<https://infoq.com/news/2026/11/quik-2-streaming>）
- TC39 Signals 提案: <https://github.com/tc39/proposal-signals>
- 【未確認】Laravel Go・Laravel Rust の描画方式、Topcoat の部分更新の機能。
