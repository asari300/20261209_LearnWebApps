# portal

LearnWebApps の入口になる Astro のサイト。いまは 1.1 の骨組みだけ（レイアウト、トップ、`/healthz`）。章の一覧やギャラリー、Wiki のページは 1.2 以降で足す。

```bash
pnpm install --frozen-lockfile
pnpm dev          # http://127.0.0.1:4321/
pnpm check        # astro check（型と .astro の検査）
pnpm build        # dist/ に静的に出す
pnpm test         # build のあと。dist/ の出力を確かめる（node:test）
pnpm glossary:seed   # build のあと dist/glossary/seed.json を spec/wiki/seed.json に写す（原稿を直したら実行してコミット）
```

用語集の原稿（`content/glossary/`）の検査は、ビルドと `astro check` の中で動く（`src/glossary/`、書き方は [content/glossary/README.md](../../../content/glossary/README.md)）。別の置き場は環境変数 `GLOSSARY_DIR` で指す（試験が fixtures を指す）。`pnpm test` には、検査の試験と、違反のある原稿で `astro build` が失敗する試験（一時フォルダに出力する）、`seed.json`・JSON-LD の試験（網なし）、`spec/wiki/seed.json` が今の原稿からの出力と一致する試験が入る。

機械可読な出力（2.4）: `/glossary/seed.json`（全実装の初期データ）と `/glossary/terms.jsonld`（JSON-LD。`@id` の元は `astro.config.mjs` の `site`）。作る関数は `src/glossary/seed.ts`・`jsonld.ts`。

リポジトリの根からは `mise run portal:check`（上の導入・check・build・test を順に）。ツールの版（Node、pnpm）は根の `mise.toml`。Astro の利用状況の送信は、根の `mise.toml` の `[env]` で止めている（`mise` の外で動かすときは `ASTRO_TELEMETRY_DISABLED=1` を付ける）。

解説の下書き: [1.1 骨組み](../../../content/chapters/01-astro-portal/1-1-skeleton.md)、[2.1 用語のスキーマ](../../../content/chapters/02-glossary-ontology/2-1-schema.md)、[2.4 機械可読な出力](../../../content/chapters/02-glossary-ontology/2-4-export.md)

## Summary (English)

The entry-point site of LearnWebApps, built with Astro 7 (`output: 'static'`). This is only the 1.1 skeleton: a base layout, an index page and a static `/healthz` endpoint (JSON containing `{"status":"ok"}`). The glossary manuscripts in `content/glossary/` are validated during build and `astro check` (`src/glossary/`); `GLOSSARY_DIR` points to another directory (tests use fixtures). Static endpoints `/glossary/seed.json` and `/glossary/terms.jsonld` emit the machine-readable glossary; `pnpm glossary:seed` copies the former to `spec/wiki/seed.json`, and a test fails if the copy is stale. Dependencies are pinned in `package.json` and `pnpm-lock.yaml`; Node and pnpm versions come from the root `mise.toml`. `mise run portal:check` runs install (frozen lockfile), `astro check`, `astro build` and a small `node:test` check of `dist/`. `app.toml` has `kind = "static"` (format: `spec/wiki/README.md` section 13).
