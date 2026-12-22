# portal

LearnWebApps の入口になる Astro のサイト。いまは 1.1 の骨組み（レイアウト、トップ、`/healthz`）と、用語集のページ（`/glossary/`、2.3）。章の原稿と各実装の `app.toml` は content collections で読み、トップに件数を出す（1.2。検査は `src/catalog/`、置き場の差し替えは `CHAPTERS_DIR`・`APPS_DIR`）。トップは実装のギャラリーと進み具合（1.3。`components/Card.astro`・`StatusBadge.astro`・`Progress.astro`、集計は `src/catalog/progress.ts`）。サムネイルは `src/assets/thumbs/<id>.png` で、リポジトリの根の `mise run portal:thumbs`（`scripts/shoot.py`）で撮り直してコミットする。章の解説（`/chapters/`、`/chapters/<原稿のファイル名>/`）と検索（`/search/`）は 1.5。原稿の相対リンクは、サイトにページがあるものは URL に直し、ほかはパスの文字にする（`src/chapters/pages.ts`）。検索の索引はビルドの後ろで Pagefind が `dist/pagefind/` に作る（入るのは用語のページと章の節の題。`data-pagefind-body`）ので、`pnpm dev` では引けない。用語の名前（日本語名・英語名・読み・別名）が検索語で始まる語は、`/search/names.json` との突き合わせで Pagefind の結果より前に出す（`src/search/render.ts`）。

島（1.4）は `src/islands/`。トップの絞り込み（`GalleryFilter.svelte`、`client:load`。条件の判定は `src/catalog/filter.ts`）と、起動コマンドの複写（`CopyCommand.tsx`、React、`client:visible`）。島どうしは `CustomEvent` で連絡する。JavaScript が無ければ操作部品は出ず、カードは全部見える。client ディレクティブの比較は `/lab/directives/`。

```bash
pnpm install --frozen-lockfile
pnpm dev          # http://127.0.0.1:4321/
pnpm check        # astro check（型と .astro の検査）
pnpm build        # dist/ に静的に出し、pagefind で検索の索引を作る
pnpm test         # build のあと。dist/ の出力を確かめる（node:test）
pnpm glossary:seed   # build のあと dist/glossary/seed.json を spec/wiki/seed.json に写す（原稿を直したら実行してコミット）
```

用語集の原稿（`content/glossary/`）の検査は、ビルドと `astro check` の中で動く（`src/glossary/`、書き方は [content/glossary/README.md](../../../content/glossary/README.md)）。別の置き場は環境変数 `GLOSSARY_DIR` で指す（試験が fixtures を指す）。`pnpm test` には、検査の試験と、違反のある原稿や `app.toml` で `astro build` が失敗する試験（`test/build.test.mjs`。一時フォルダに出力する）、`seed.json`・JSON-LD の試験（網なし）、`spec/wiki/seed.json` が今の原稿からの出力と一致する試験が入る。

機械可読な出力（2.4）: `/glossary/seed.json`（全実装の初期データ）と `/glossary/terms.jsonld`（JSON-LD。`@id` の元は `astro.config.mjs` の `site`）。作る関数は `src/glossary/seed.ts`・`jsonld.ts`。

用語集の画面（2.3）: `/glossary/`（五十音・ABC・分類の 3 つの節を 1 ページに並べた索引。JavaScript なし）と `/glossary/<slug>/`（定義・出典・関係 8 種・近傍の静的 SVG・その語の JSON-LD・原稿の本文）。ページは `src/pages/glossary/`、純粋な部分は `src/glossary/` の `relations.ts`（逆向きの導出）・`groups.ts`（索引の分け方）・`neighborhood.ts`（図の座標）。Wiki のページの URL は `/glossary/` に揃えた（`/wiki/` は使わない。`doc/plan/README.md` の 7.4）。

リポジトリの根からは `mise run portal:check`（上の導入・check・build・test を順に）。ツールの版（Node、pnpm）は根の `mise.toml`。Astro の利用状況の送信は、根の `mise.toml` の `[env]` で止めている（`mise` の外で動かすときは `ASTRO_TELEMETRY_DISABLED=1` を付ける）。

解説の下書き: [1.1 骨組み](../../../content/chapters/01-astro-portal/1-1-skeleton.md)、[1.2 content collections](../../../content/chapters/01-astro-portal/1-2-content-collections.md)、[1.3 ギャラリーと達成度](../../../content/chapters/01-astro-portal/1-3-gallery.md)、[1.4 島と混在](../../../content/chapters/01-astro-portal/1-4-islands.md)、[1.5 章の画面と検索](../../../content/chapters/01-astro-portal/1-5-chapters-search.md)、[2.1 用語のスキーマ](../../../content/chapters/02-glossary-ontology/2-1-schema.md)、[2.3 Wiki の画面](../../../content/chapters/02-glossary-ontology/2-3-pages.md)、[2.4 機械可読な出力](../../../content/chapters/02-glossary-ontology/2-4-export.md)

## Summary (English)

The entry-point site of LearnWebApps, built with Astro 7 (`output: 'static'`). The base is the 1.1 skeleton: a base layout, an index page and a static `/healthz` endpoint (JSON containing `{"status":"ok"}`). The glossary manuscripts in `content/glossary/` are validated during build and `astro check` (`src/glossary/`); `GLOSSARY_DIR` points to another directory (tests use fixtures). The glossary pages (2.3) are static: `/glossary/` (index with three sections: gojuon, ABC, categories; no JavaScript) and `/glossary/<slug>/` (definition, sources, eight relation kinds with inverses derived at build time, a static SVG of the one-step neighborhood, per-term JSON-LD). Static endpoints `/glossary/seed.json` and `/glossary/terms.jsonld` emit the machine-readable glossary; `pnpm glossary:seed` copies the former to `spec/wiki/seed.json`, and a test fails if the copy is stale. Dependencies are pinned in `package.json` and `pnpm-lock.yaml`; Node and pnpm versions come from the root `mise.toml`. `mise run portal:check` runs install (frozen lockfile), `astro check`, `astro build` and a small `node:test` check of `dist/`. Since 1.2, chapter manuscripts (`content/chapters/*/*.md`) and each implementation's `app.toml` are also content collections, checked by `src/catalog/` (`CHAPTERS_DIR` and `APPS_DIR` override the locations). `app.toml` has `kind = "static"` (format: `spec/wiki/README.md` section 13). Since 1.3 the index page is a static gallery of the implementations with build-time progress (27 chapter cells). Thumbnails in `src/assets/thumbs/` are committed; `mise run portal:thumbs` (Playwright, `scripts/shoot.py`) retakes them, CI does not. Since 1.5 the manuscripts are rendered at `/chapters/` and `/chapters/<file name>/` (relative links are rewritten to site pages, or turned into plain repository paths), and `/search/` queries a Pagefind index built after `astro build` from the term pages and the chapter section titles, listing first the terms whose name, reading or alias starts with the query (`/search/names.json`); search needs JavaScript and does not work under `astro dev`. Since 1.4 two islands sit on top of the static gallery: a Svelte filter (`client:load`) and a React copy button for each start command (`client:visible`), talking through a `CustomEvent`; without JavaScript every card stays visible and the controls stay hidden. `/lab/directives/` compares the five client directives.
