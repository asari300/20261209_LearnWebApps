# S035 `astro-portal-islands`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s035-astro-portal-islands` |
| worktree | `.git-worktree/s035-astro-portal-islands` |
| 章と節 | 第 1 章 1.4 |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

島と混在の節。ギャラリーの絞り込み（Svelte）と起動コマンドの複写（React）、client ディレクティブの比較ページ、島の枠、アクセシビリティ、ページの重さの測定、試験、解説の下書き。依存はプランが挙げる Svelte と React の統合だけ。

## 決めたこと（依頼の範囲で既定のまま進めた）

- 版はプランの表のとおり（`@astrojs/svelte` 9.1.6、`svelte` 5.60.2、`@astrojs/react` 7.1.9、`react`・`react-dom` 19.3.1）。統合の peer の `react-dom`・`@types/react` 19.3.4・`@types/react-dom` 19.3.0 も直接の依存にした。
- 絞り込みの軸は、言語・種類・状態・目標レベル。`tags` はデータに無い。
- 絞り込みの島はカードを描かず、`hidden` を切り替えるだけ。操作部品は JS が動くまで `hidden`。
- 起動の欄を `cd src/<dir> && <start>` にして、見える文字と複写する文字を同じにした。
- `DevEmbed.astro` は作らない。`app.toml` にポートの項目が無く（足すのは契約 13 の変更）、基準実装は CORS を出さないので別オリジンから `/healthz` の応答を読めない。プランの 11 の「URL の許可」の試験も、対象が無いので無い。
- `IslandFrame.astro` は題・説明・枠だけ。出典と戻るリンクは、`/lab/<slug>/` の成果物ができてから足す。
- 型の検査: `.svelte` の中は `astro check` が見ない（`svelte-check` は足さない）。分岐のある判定は `filter.ts` に置いた。
- サムネイルは撮り直して見たが、島は画面の外で、差は章の原稿の件数だけなので、コミットしなかった。

## やったこと

- `src/Astro/portal/`: `islands/`（`GalleryFilter.svelte`・`CopyCommand.tsx`・`HydrationProbe.svelte`・`events.ts`）、`catalog/filter.ts`、`components/IslandFrame.astro`、`pages/lab/directives.astro`、`Card.astro`・`index.astro`・`global.css`、状態と種類の表示名を `filter.ts` にまとめた（`StatusBadge.astro`・`Progress.astro`・`Card.astro`）、`astro.config.mjs`・`tsconfig.json`・`package.json`・ロック、README。
- 試験: `test/islands.test.mjs` を新設。`glossary-pages.test.mjs` の「script が無い」の除外に 2 ページを足した。`chapters-dist.test.mjs` の innerHTML の検査は、島の実行時が含むので、検索の画面が読むものに絞った。
- `content/chapters/01-astro-portal/1-4-islands.md`（新設）、`CLAUDE.md`（1 行）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 検査一式 | `mise run check` | 終了コード 0（`main` の取り込み後） |
| ポータルの試験 | `pnpm test` | 84 件 → 89 件、失敗 0 |
| `astro check` | `pnpm check` | error 0、warning 0、hint 1（`content.config.ts`、前から） |
| 画面 | `pnpm build` | HTML 129（`main` の取り込み後） |
| headless の Chromium（`127.0.0.1`、コミットしない使い捨ての道具） | キーボードの絞り込み、解除、章のマスのリンク、複写 2 回と失敗 1 回、JS なし、幅 375px、client 指示 5 種 | 期待どおり。console の error・warning 0、横のはみ出し 0 |
| ブラウザでの見た目と操作、読み上げ | | 【未確認: ブラウザでの観察はユーザーが行う】 |

JS のファイル（`_astro/*.js`。前 → 後）:

| ページ | 前 | 後 |
| --- | --- | --- |
| トップ、開いた直後（1280×800） | 0 本 | 5 本 47,990 B（gzip 19,403） |
| トップ、カードまでスクロール後 | 0 本 | 8 本 269,404 B（gzip 88,686） |
| `/lab/directives/` | 無い | 4 本 46,249 B（gzip 18,400） |
| 用語集の索引・用語 1 件、章の一覧・節 1 本 | 0 本 | 0 本 |

- トップの HTML: 9,364 B → 19,348 B（gzip 5,999）。埋め込みのスクリプトは 3 個 5,429 B。
- ステージした差分の漏洩検査: 0 件

## 残したこと

- 1.6（SSR・アダプタ・アクション）への引き継ぎ:
  - アダプタを入れると出力が `dist/client` になる。`dist/` を読む試験（`islands.test.mjs` を含む）と `build` の `pagefind --site` を直す。
  - `/lab/` は `pages/lab/`。`output: 'static'` のまま、要求時に描くページだけ `prerender = false`。
  - スクリプトのあるページを足すときは、`glossary-pages.test.mjs` の `scripted` に足す。
  - `markRead` のアクションの画面をフォームで作れば、島は要らない。
- `DevEmbed.astro` は、`app.toml` にポートが入るか、別の置き場が決まってから。
- `client:only` の実物（WebGL）は第 25 章。`src/islands/registry.ts` と `/lab/<slug>/` は、成果物が無いので作っていない。
