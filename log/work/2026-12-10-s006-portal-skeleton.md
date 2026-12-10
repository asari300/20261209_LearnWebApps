# S006 `portal-skeleton`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s006-portal-skeleton` |
| worktree | `.git-worktree/s006-portal-skeleton` |
| 章と節 | 第 1 章 1.1（骨組み） |
| セッション記録 | まだ無い（検収のあとにスーパーバイザーが保存する） |

## 依頼

Astro のポータル `src/Astro/portal/` の最小の骨組み（`package.json`・`pnpm-lock.yaml`・`astro.config.mjs`・`tsconfig.json`・`Base.astro`・`index.astro`・`healthz.ts`・`global.css`・`app.toml`・`README.md`）、根の `mise.toml` への `pnpm` と `portal:check`（`check` から呼ぶ）、`dist/` の最小の試験、解説の下書き、`CLAUDE.md` と `.gitignore` の更新。1.2 以降（content collections、ギャラリー、島、Wiki のページ、検索、SSR、アクション）は作らない。

## 決めたこと

- **版**（確認日 2026-12-10、`npm view` と `mise ls-remote`）:

  | もの | プラン | 今のレジストリ | 採った版 | 理由 |
  | --- | --- | --- | --- | --- |
  | astro | 7.4.14 | 7.4.14（`latest`。公開 2026-12-01） | 7.4.14 | 一致 |
  | typescript | 6.0.3 | 7.0.2（6.x の最新は 6.0.3） | 6.0.3 | `@astrojs/check` 0.9.12 の peer が `^5.0.0 \|\| ^6.0.0` で、7 は範囲の外 |
  | @astrojs/check | （プランに無い） | 0.9.12 | 0.9.12 | `astro check` に要る |
  | pnpm | 12.14.0 | 12.28.0 | 12.28.0 | プランの版は古い。`mise ls-remote pnpm` にも 12.28.0 がある |
  | Node | 24 | （根の `mise.toml` が 26。解決は 26.15.0） | 根のまま | 根が正（README 7.4）。astro の engines は `>=22.23.4` で満たす |

  プランの `chapters/01-astro-portal.md` の 1.1 の行を、この版に直した。
- **pnpm は mise で入れる**（`pnpm = "12.28.0"`）。手元のグローバルの mise に `pnpm = "latest"` があるが、プロジェクトの版を固定するため根に足した。`package.json` の `packageManager` も `pnpm@12.28.0`。
- **Astro のテレメトリは、根の `mise.toml` の `[env]` に `ASTRO_TELEMETRY_DISABLED = "1"`**。`astro telemetry disable` はホームの設定ファイルに書くので使わない。`@astrojs/telemetry` がこの環境変数を読むことを、`node_modules` の中で確かめた。mise の外（素の `pnpm build`）では付かないので、README に書いた。
- **`portal:check` は `dir = "src/Astro/portal"`** で、`pnpm install --frozen-lockfile`、`pnpm check`、`pnpm build`、`pnpm test` を順に実行する。`check` の `depends` に足した。CI のワークフローは変えていない（`mise run check` を回すだけなので）。
- **`/healthz` は `{"status":"ok","framework":"astro"}`**。`{"status":"ok"}` を含む JSON。プラン 4 章の「静的なテキスト `ok`」とは違うが、依頼に従った。
- **`app.toml`** は `kind = "static"`、`state = "wip"`、`build`・`start` を書く（`pnpm preview --port 4321`）。`level` は書かない（契約テストの対象外）。`run.py` は `kind` が `server` でないものを終了コード 2 にする（試験は対象外）。
- **試験は `node:test`**（`test/dist.test.mjs`。依存を足さない）。外部参照の検査は `<script|link|img|iframe>` の `src`・`href` が `http(s)://` か `//` で始まるものだけを見る（`<a href>` の外部リンクは CDN ではないので許す）。
- **`devToolbar` を無効にした**（`astro.config.mjs`）。dev のときの余計な UI と外部への通信の可能性を減らすため。
- **ホスト**: `pnpm dev`・`pnpm preview` は `--host 127.0.0.1` を付けた。
- `.gitignore`: `dist/` は既にあった。`.astro/` を足した。`node_modules/` も既にあった。

## やったこと

- `src/Astro/portal/` に骨組み一式（上の依頼のとおり）と `test/dist.test.mjs`
- `mise.toml`（`pnpm`、`[env]`、`portal:check`、`check` の依存）、`mise.lock`（`mise lock` で pnpm の 28 のプラットフォーム分）
- `content/chapters/01-astro-portal/1-1-skeleton.md`（解説の下書き。出典 URL と確認日つき。用語とカードは作っていない）
- `CLAUDE.md` の 2 章の表（`src/`・`content/`）と 3 章（pnpm、`portal:check`、テレメトリ）
- `doc/plan/chapters/01-astro-portal.md` の 1.1 の行（版）
- `.gitignore`（`.astro/`）

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 導入・check・build | `src/Astro/portal/` で `pnpm install --frozen-lockfile && pnpm check && pnpm build` | ○ 終了コード 0（6 秒） |
| `astro check` の error | `pnpm check` | ○ 0 errors、0 warnings、0 hints（6 ファイル） |
| 試験 | `pnpm test`（`node --test test/`） | ○ 3 件通過、失敗 0 |
| 全体の検査 | `LD_LIBRARY_PATH=<一時の libxml2 の場所> mise run check` | ○ 終了コード 0（16 秒。`wiki:test` は `reached L2 (target L2)`） |
| 不正な HTML でビルドが止まる | `<div><p>x` だけの `.astro` を置いて `pnpm build` | ○ `CompilerError: Unexpected token`。直したら 0（確認後に消した） |
| `node_modules/`・`dist/`・`.astro/` がコミットに入っていない | `git status --porcelain` | ○ 入っていない |
| ステージした差分の漏洩検査 | finish-session の 3 の `LEAK` | 0 件 |

## 残したこと

- 1.2 以降は作っていない。`src/content.config.ts`、`src/lib/`、`src/components/`、`src/islands/`、Pagefind、アダプタ、`apps.json`、サムネイルは無い。
- `check` の中の `portal:check` は、`depends` のため `md:lint` などと並行して走る。`pnpm install` はネットワークを使う（CI では毎回）。pnpm のストアのキャッシュを CI で効かせるかは、遅いと分かってから決める。
- `pnpm install` が出した `typescript` の新しい版の通知は、上の理由で無視した。TypeScript 7 は、`@astrojs/check` が対応してから上げる【未確認: いつ対応するか】。
- sharp などのビルドスクリプトの承認は、今の依存では要らなかった（警告なし）。画像最適化を使う節（1.3 以降のサムネイル）で、`pnpm` の警告が出たら対処する。
- ブラウザでの確認と `pnpm preview` / `dev` の実起動は、このセッションでは行っていない。
- `app.toml` の `start`（`pnpm preview --port 4321`）の動作は【未確認】（起動していない）。
- Hurl は手元では素のままでは動かない（`libxml2.so.2` が無い）。一時の回避を付けて `wiki:test` を通した。恒久の対処はユーザーが決める。
