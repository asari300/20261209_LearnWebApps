# portal

LearnWebApps の入口になる Astro のサイト。いまは 1.1 の骨組みだけ（レイアウト、トップ、`/healthz`）。章の一覧やギャラリー、Wiki のページは 1.2 以降で足す。

```bash
pnpm install --frozen-lockfile
pnpm dev          # http://127.0.0.1:4321/
pnpm check        # astro check（型と .astro の検査）
pnpm build        # dist/ に静的に出す
pnpm test         # build のあと。dist/ の出力を確かめる（node:test）
```

リポジトリの根からは `mise run portal:check`（上の導入・check・build・test を順に）。ツールの版（Node、pnpm）は根の `mise.toml`。Astro の利用状況の送信は、根の `mise.toml` の `[env]` で止めている（`mise` の外で動かすときは `ASTRO_TELEMETRY_DISABLED=1` を付ける）。

解説の下書き: [content/chapters/01-astro-portal/1-1-skeleton.md](../../../content/chapters/01-astro-portal/1-1-skeleton.md)

## Summary (English)

The entry-point site of LearnWebApps, built with Astro 7 (`output: 'static'`). This is only the 1.1 skeleton: a base layout, an index page and a static `/healthz` endpoint (JSON containing `{"status":"ok"}`). Dependencies are pinned in `package.json` and `pnpm-lock.yaml`; Node and pnpm versions come from the root `mise.toml`. `mise run portal:check` runs install (frozen lockfile), `astro check`, `astro build` and a small `node:test` check of `dist/`. `app.toml` has `kind = "static"` (format: `spec/wiki/README.md` section 13).
