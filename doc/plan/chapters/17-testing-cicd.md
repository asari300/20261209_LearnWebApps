# 第 17 章 テストと CI/CD — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`ci_plan.py`・`ci.yml` の雛形）、第 7〜12 章（検査する実装。少なくとも 2 言語ぶん）、第 1 章（リリースするポータル）、第 15 章（アクセシビリティの基準）
- 見積もり: 節 7 個、セッション 6 回

## 1. ねらい

- テストの種類（単体・結合・E2E・契約・視覚の回帰・アクセシビリティ）を、用語集 Wiki のどの層で何を確かめるかに対応づけて説明できる。
- 第 0 章の Hurl の契約テストを読み、Playwright と Schemathesis が足すもの（JS の実行、画面の操作、OpenAPI からの自動生成）との違いが分かる。
- 7 言語（TypeScript・Python・Rust・Go・PHP・Ruby・Elixir）のテスト・lint・整形・型の道具を、同じ物差しで対照できる。
- GitHub Actions の workflow を、matrix・キャッシュ・成果物・差分だけの検査で組み、手元で actionlint と zizmor で検査できる。
- 依存の自動更新（Renovate・Dependabot）と毎週の「鮮度」の検査で、古くなった実装を見つける運用が分かる。
- リリースとデプロイの流れ（タグ、成果物、承認つきの environment）を設計でき、どこからがユーザーの操作かを線引きできる。

## 2. 範囲

- やること: テストの層の解説と対照表、`spec/wiki/e2e/`（Playwright・axe・視覚の回帰）、Schemathesis の演習、`app.toml` の `[check]` と `mise run wiki:lint`、`ci_plan.py` の拡張（変えた実装だけの matrix）、`ci.yml` の仕上げ、`freshness.yml` と `freshness.py`、`renovate.json`（と Dependabot の比較）、`release.yml` の雛形、workflow の手元での検査。
- やらないこと: 契約そのものの変更（第 0 章）、GitHub Actions の OIDC とクラウドへの認証（第 14 章）、Cloudflare への実際のデプロイ（第 21 章とユーザー）、負荷試験と性能の比較（第 26 章）、WCAG の基準の決定（第 15 章）、GitHub 上で workflow を実際に回すこと・Renovate の App を入れること（ユーザーの判断）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（2026-12-09 確認） |
| --- | --- | --- | --- |
| 17.1 テストの層 | `content/chapters/17-testing-cicd/01-layers.md`（層の図と、Wiki の機能ごとの検査の割り当て表） | テストのピラミッドとトロフィー、何をどの層で見るか | 解説のみ |
| 17.2 契約テストを読む | `02-contract.md`、`mise run wiki:fuzz <dir>` | Hurl の読み方、OpenAPI からの性質ベースの検査 | Hurl 8.1.0（第 0 章）、Schemathesis 4.35.2 |
| 17.3 E2E・アクセシビリティ・視覚 | `spec/wiki/e2e/`（pnpm の独立プロジェクト） | Playwright の locator と自動待機、axe、スクリーンショットの比較 | @playwright/test 1.65.2、@axe-core/playwright 4.14.1 |
| 17.4 lint・整形・型 | `app.toml` の `[check]`、`mise run wiki:lint <dir>`、`03-lint.md`（7 言語の対照表） | 静的検査の分担、整形の差分を 0 にする | Biome 2.6.10、ruff 0.17.6、ty 1.3.0・mypy 2.4.1、pytest 9.2.0、vitest 5.1.2、ほかは各言語の章の版 |
| 17.5 GitHub Actions | `ci_plan.py` の出力 `wiki_dirs`、`ci.yml` の `wiki` ジョブ、`mise run ci:lint` | matrix、キャッシュ、成果物、差分だけの検査、権限の最小化 | actions/checkout v7.0.1、actions/cache v6.1.0、actions/upload-artifact v7.0.2、jdx/mise-action v5.6.0、actionlint 1.7.12、zizmor 1.33.1、act 0.2.99（手元 0.2.89） |
| 17.6 依存の更新と鮮度 | `renovate.json`、`.github/workflows/freshness.yml`、`.github/scripts/freshness.py` とその試験 | Renovate と Dependabot の違い、まとめ方、毎週の全実装の検査 | renovate 45.24.7（npm） |
| 17.7 リリースとデプロイ | `.github/workflows/release.yml`（ポータルのビルドと成果物）、`05-release.md` | タグ、成果物、environment の承認、ロールバック | GitHub Actions の environment（デプロイ先は第 21 章） |

### 3.1 テストの層と Wiki の割り当て（17.1）

| 層 | Wiki での例 | 置き場 | 道具 |
| --- | --- | --- | --- |
| 単体 | slug の検証、LIKE のエスケープ、関係の逆向きの導出 | 各実装の中（言語の慣習の場所） | 言語ごと（3.4） |
| 結合 | SQLite に書いて読む、seed の読み込み | 各実装の中 | 言語ごと |
| 契約 | L0〜L2 の HTTP の応答 | `spec/wiki/tests/*.hurl`（第 0 章） | Hurl |
| 性質ベース | OpenAPI に合わない応答、500 が出ないか | `wiki:fuzz` | Schemathesis |
| E2E | 検索して詳細へ、フォームで作成して PRG で戻る | `spec/wiki/e2e/tests/flow.spec.ts` | Playwright |
| アクセシビリティ | axe の重大な違反 0、キーボードだけで作成できる | `spec/wiki/e2e/tests/a11y.spec.ts` | @axe-core/playwright |
| 視覚の回帰 | `/terms/http` の見た目が変わらない | `spec/wiki/e2e/tests/visual.spec.ts` | `toHaveScreenshot` |

各実装の単体・結合のテストは各言語の章が書く。この章は「最低 1 本の単体テストを持ち、`[check] test` で回る」ことだけを約束にする。

### 3.2 契約テストの読み解きと Schemathesis（17.2）

- `02-contract.md` で `l2_write.hurl` を 1 行ずつ読む（CSRF のトークンを `xpath` で取り `urlEncode` で埋める所、`[Asserts]` の XPath・JSONPath）。
- `wiki:fuzz <dir>` は `python3 -I spec/wiki/run.py exec <dir> -- uvx schemathesis==4.35.2 run spec/wiki/openapi.yaml --url "$BASE_URL" --checks all --max-examples 50`。`run.py exec` は第 0 章に依頼する（12）。
- 完了条件には入れない（実装によって 500 が見つかるのは教材の素材）。見つかった不具合は演習と第 13 章の題材に回す。

### 3.3 Playwright（17.3）

- `spec/wiki/e2e/` に `package.json`・`pnpm-lock.yaml`・`playwright.config.ts`・`tests/{flow,a11y,visual}.spec.ts`。`baseURL` は環境変数 `BASE_URL`、`workers: 1`、`projects` は chromium だけ、`retries: process.env.CI ? 1 : 0`、`reporter` は CI で `html` と `github`。
- locator は第 0 章 4.4 の `id`・`data-*` と、`getByRole` を使う（CSS のクラスに頼らない）。
- a11y: `new AxeBuilder({ page }).withTags(["wcag2a","wcag2aa","wcag21aa","wcag22aa"])` で `/`・`/terms`・`/terms/http`・`/terms/new` を見て、`impact` が `serious`・`critical` の違反 0。基準のタグは第 15 章の決定に合わせて直す。
- 視覚の回帰: `@visual` のタグを付け、基準の画像は `tests/visual.spec.ts-snapshots/<id>/` に実装ごとに置く。フォントの差で落ちるので、CI では `--grep-invert @visual` で外し、手元（WSL）だけで比べる。
- mise のタスク: `wiki:e2e <dir>` = `python3 -I spec/wiki/run.py exec <dir> -- pnpm -C spec/wiki/e2e exec playwright test`。

### 3.4 7 言語の道具の対照表（17.4）

| 言語 | テスト | lint | 整形 | 型 |
| --- | --- | --- | --- | --- |
| TypeScript | vitest 5.1.2、`node --test` | Biome 2.6.10（か ESLint） | Biome（か Prettier） | `tsc --noEmit` |
| Python | pytest 9.2.0 | `ruff check` 0.17.6 | `ruff format --check` | ty 1.3.0 か mypy 2.4.1 |
| Rust | `cargo test` | `cargo clippy -- -D warnings` | `cargo fmt --check` | コンパイラ |
| Go | `go test ./...` | `go vet`（golangci-lint は任意） | `gofmt -l`（出力 0 行） | コンパイラ |
| PHP | Pest か PHPUnit | PHPStan（Larastan） | Laravel Pint `--test` | PHPStan |
| Ruby | Minitest（Rails の既定） | RuboCop | RuboCop | なし（RBS・Sorbet は任意） |
| Elixir | ExUnit | Credo | `mix format --check-formatted` | コンパイラの型検査、Dialyzer は任意 |

TS・Python 以外の道具の版は、各言語の章が mise とロックで固定し、この表は名前と命令だけを持つ（版は【未確認】）。

`app.toml` に足す節（形は第 0 章に依頼）:

```toml
[check]
test = "uv run pytest -q"
lint = "uv run ruff check ."
fmt = "uv run ruff format --check ."
types = "uv run ty check"
```

`wiki:lint <dir>` は `[check]` の `lint`・`fmt`・`types` を順に回し、どれかが 0 以外なら失敗する（空の項目は省く）。実装は `.github/scripts/wiki_check.py`（標準ライブラリだけ。`tomllib`）。

### 3.5 GitHub Actions（17.5）

第 0 章の `ci_plan.py` と `ci.yml`（手動起動だけ）を引き継いで仕上げる。GlobeMode の `ci_plan.py`（`FULL_TRIGGERS`・40 件の閾値・`[full-ci]`・毎週の全体検査・逆依存の閉包）を前例にする。

- `ci_plan.py` に出力 `wiki_dirs`（JSON の配列）と `e2e`・`docs` を足す。規則: `spec/wiki/*`・`mise.toml`・`mise.lock`・`.github/*` の変更は全実装、`src/<言語>/wiki-*/` の変更はその実装だけ、`content/*` だけなら `docs` だけ、`spec/wiki/e2e/*` は `e2e` を立てて代表 2 実装。
- `ci.yml` の `wiki` ジョブ: `strategy.matrix.dir: ${{ fromJSON(needs.plan.outputs.wiki_dirs) }}`、`fail-fast: false`、`max-parallel: 4`。手順は checkout → `jdx/mise-action@v5`（`install_args` は `app.toml` の `[ci] tools`）→ 言語ごとのキャッシュ → `mise run wiki:lint` → `[check] test` → `mise run wiki:test`。
- キャッシュ: mise-action の内蔵キャッシュ、Rust は `Swatinem/rust-cache@v2`（`workspaces: <dir>`）、pnpm・uv・go・mix・bundle は `actions/cache@v6` を lock ファイルのハッシュで。キャッシュはリポジトリあたり既定 10 GB、7 日使わないと消える。
- 成果物: 失敗時に `playwright-report/` と `spec/wiki/results/*.json` を `actions/upload-artifact@v7`（`retention-days: 7`）。
- 安全: 全 workflow の先頭に `permissions: contents: read`、サードパーティのアクションは SHA で固定するかを 13 の問 3 で決める。`pull_request_target` は使わない。
- 手元の検査（エージェントの範囲）: `mise run ci:lint` = `actionlint` と `zizmor .github/workflows`、`python3 .github/scripts/test_ci_plan.py`、`act -l`（一覧だけ）。mise の `[tools]` に `"aqua:rhysd/actionlint"` と `zizmor` を足す（入れるのはセッションの中で。今回は入れない）。

`act` について（2026-12-09 に手元で確かめた）: `act -l` は Docker が無くても workflow の一覧を出せた。`act -n -P ubuntu-24.04=-self-hosted`（コンテナを使わずホストで動かす）は、リモートのアクションの取得で失敗した。ホストのモードは手元の環境を書き換えうるので、この教材では `act -l` と actionlint・zizmor だけを使い、実行は GitHub 側に任せる。

### 3.6 依存の更新と鮮度（17.6）

- Renovate を第一案にする。理由: Renovate には mise の manager があり `mise.toml` と `mise.lock` を更新できる（Dependabot の対応表に mise は無い）。言語ごとの依存（npm・pnpm・uv・cargo・gomod・composer・bundler・mix）と GitHub Actions は両方が扱える。
- `renovate.json`: `extends: ["config:recommended"]`、`schedule: ["before 6am on monday"]`、`timezone: "Asia/Tokyo"`、`minimumReleaseAge: "3 days"`、実装ごとに 1 本の PR にまとめる `packageRules`（`matchFileNames: ["src/*/wiki-*/**"]` と `groupName` の組）、mise と Actions は別の束。`npx --yes --package renovate@45.24.7 renovate-config-validator` で検査する。
- 比較のため、解説の `04-deps.md` に Dependabot の `dependabot.yml`（`directories` と `groups`）の同等の例を載せる（`.github/` にファイルとしては置かない）。
- `freshness.yml`: `schedule: cron "0 18 * * 0"`（月曜 03:00 JST）と `workflow_dispatch`。全 `app.toml` を matrix にし、各実装で `mise install`・依存の解決（lock を更新した版）・`wiki:test` を回す。
- `freshness.py`: 各実装を「新鮮・要注意・古い」に分ける。古い: 最新の依存で L2 が落ちる、または `results/<id>.json` の契約の版が `openapi.yaml` の `info.version` より古い。要注意: 実装のディレクトリの最後のコミットが 180 日より前。結果を `freshness.json` の成果物と `$GITHUB_STEP_SUMMARY` の表に出し、第 1 章の進捗表が読める形にする。試験は `test_freshness.py`（固定の入力 6 件）。

### 3.7 リリースとデプロイ（17.7）

- `release.yml`: `push: tags: ["portal-v*"]` と `workflow_dispatch`。ジョブ `build`（Astro のビルド → `dist/` を成果物、GitHub Release に添付）と `deploy`（`environment: production`、必須の承認者はユーザー、手順は第 21 章の命令を呼ぶ空の雛形）。
- 解説: 版の付け方（日付か SemVer）、成果物を 1 回だけ作って同じものを各環境に流す、ロールバックは前のタグの成果物を再デプロイ。OIDC の部分は第 14 章へのリンクだけ。

## 4. 共通お題との関係

- 新しい実装は作らない。全実装（L0〜L2）を検査する側に立つ。
- 完了の定義（README 2.5）の「lint と整形の検査が通る」を、`[check]` と `wiki:lint` で機械の条件にする。
- E2E と a11y は L1〜L2 の画面を見る。代表として `wiki-stdlib` と、JS を使う実装 1 個（第 7 章の SvelteKit を想定）に当てる。

## 5. ポータルへの載せ方

- カード「テストと CI/CD」: 概要「同じ契約で全実装を測り、変えた所だけを CI で検査する仕組みと、毎週の鮮度の検査」。サムネイルは `freshness.json` から作る実装 × 状態の表。
- 島の案: 鮮度の表（実装・言語・最後の検査日・状態の色）。`freshness.json` を第 1 章のビルドが読む。GitHub から取らず、コミットした JSON を使う。

## 6. 用語の候補

`unit-test`（単体テスト）、`integration-test`（結合テスト）、`end-to-end-test`（E2E テスト）、`test-pyramid`、`property-based-testing`、`visual-regression-testing`（視覚の回帰テスト）、`accessibility-testing`、`axe-core`、`playwright`、`locator`、`auto-waiting`（自動待機）、`flaky-test`（不安定なテスト）、`test-fixture`、`snapshot-testing`、`schemathesis`、`linter`、`formatter`、`static-type-checking`、`continuous-integration`、`continuous-delivery`、`github-actions`、`workflow`、`job-matrix`、`runner`、`dependency-cache`、`build-artifact`、`incremental-ci`（第 0 章と共有）、`actionlint`、`zizmor`、`least-privilege-token`、`dependency-update-bot`、`renovate`、`dependabot`、`lockfile-maintenance`、`supply-chain-security`、`release-tag`、`deployment-environment`、`rollback`。

関係の例: `end-to-end-test` broader `test-pyramid`／`visual-regression-testing` prerequisite `snapshot-testing`／`renovate` alternative `dependabot`／`job-matrix` broader `github-actions`／`flaky-test` related `auto-waiting`。

## 7. Anki のカードの例

目標 36 枚（穴埋め 24、穴埋め選択 12）。

```yaml
- id: Z-F17-001
  text: Playwright で要素を ARIA のロールと名前で探す locator は [[getByRole]] である。
- id: Z-F17-002
  text: GitHub Actions のキャッシュは、既定でリポジトリあたり [[10]] GB まで保存できる。
- id: Z-F17-003
  text: workflow で ${{ fromJSON(...) }} を [[strategy.matrix]] に渡すと、前のジョブが決めた一覧でジョブを並べられる。
- id: S-F17-001
  question: mise.toml と mise.lock の更新を自動で PR にできる道具は[[]]である。
  choices: ["Renovate", "Dependabot", "actionlint", "act"]
  answer: 1
- id: S-F17-002
  question: OpenAPI の定義から入力を自動で作り、API の応答を検査する道具は[[]]である。
  choices: ["Schemathesis", "Hurl", "axe-core", "zizmor"]
  answer: 1
```

## 8. 小演習の案

1. `wiki-stdlib` の詳細ページの `<h1>` を `<div>` に変え、`a11y.spec.ts` と `flow.spec.ts` のどちらが落ちるかを予想してから確かめる。
2. `ci_plan.py` の試験に「`src/Go/wiki-gin/README.md` だけの変更では `wiki_dirs` が空で `docs` だけが立つ」を足し、判定を直す。
3. `ci.yml` に `timeout-minutes` を全ジョブに足し、`actionlint` と `zizmor` の警告を 0 にする。
4. `renovate.json` に「Rust の依存は月 1 回だけ」の `packageRules` を足し、validator を通す。
5. `freshness.py` の「要注意」の日数を引数 `--warn-days` にし、試験を 1 件足す。

## 9. 前提と環境

- 要るもの: 第 0 章の mise・uv・pnpm・Hurl・Chromium（`uv run playwright install chromium` に加え、`pnpm -C spec/wiki/e2e exec playwright install chromium`。同じ版なら共有される【未確認】）、actionlint と zizmor（mise で）、act（手元に 0.2.89 がある。更新は任意）。
- RAM 7 GB: Playwright は `workers: 1`・chromium だけ。実装は同時に 1 個だけ起動する。`freshness` の全実装の検査は手元で回さず GitHub 側に任せる（手元は `wiki:all` を順番に）。
- **エージェントができること**: ファイルの作成、手元でのテスト・E2E・lint、`actionlint`・`zizmor`・`act -l`・`test_ci_plan.py`・Renovate の validator の実行、コミット（feature ブランチ）。
- **ユーザーが行うこと**: GitHub Actions を有効にして main へ push するか・PR にするか、Renovate の GitHub App を入れるか（か Dependabot を有効にするか）、`production` の environment と承認者の設定、Actions の課金と使用量の確認、Chromium の OS 依存ライブラリの `sudo` での導入、デプロイ先の操作（第 21 章）。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `testing-layers` | 17.1・17.4 の対照表の解説 | 第 0 章の 0.4 のあと。ほかと並行できる |
| 2 | `wiki-e2e-playwright` | 17.2・17.3 | 第 0 章の `run.py exec` と、JS を使う実装 1 個のあと |
| 3 | `wiki-lint-check` | 17.4 の `[check]` と `wiki:lint` | 実装が 3 言語以上になってから。2 と並行できる |
| 4 | `ci-matrix` | 17.5 | 第 0 章の 0.5（`ci-incremental`）と 3 のあと |
| 5 | `deps-freshness` | 17.6 | 4 のあと |
| 6 | `release-flow` | 17.7 | 第 1 章のポータルが立ってから。5 と並行できる |

## 11. 完了の定義

- 17.1・17.4 の解説: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。対照表の 7 言語すべてに 4 列が埋まっている。
- 17.2: `mise run wiki:fuzz src/Python/wiki-stdlib` が終了まで走る（見つけた不具合の件数を作業記録に書く。0 件でなくてよい）。
- 17.3: `mise run wiki:e2e src/Python/wiki-stdlib` と JS の代表 1 個で flow・a11y が通る。`@visual` は手元で 2 回続けて通る（不安定でない）。
- 17.4: `wiki:lint` が全 `app.toml` で終了コード 0。整形をわざと崩すと 0 以外になる。
- 17.5: `mise run ci:lint` の警告 0。`test_ci_plan.py` が通り、`spec/wiki/` の変更で全実装、1 実装だけの変更でその 1 個、`content/` だけで `wiki_dirs` が空になる。`act -l` に全ジョブが出る。
- 17.6: Renovate の validator が通る。`test_freshness.py` が通る。`freshness.yml` が actionlint を通る。
- 17.7: `release.yml` が actionlint と zizmor を通る。`deploy` ジョブに `environment: production` がある。
- 全節: `mise run md:lint` の警告 0。カードの検証の ERROR 0。

## 12. 他章との分担と依頼

- 第 0 章へ: (1) `run.py exec <dir> -- <cmd>`（起動して `BASE_URL` を渡し、命令の終了後に止める）を足してほしい。(2) `app.toml` に `[check]`（`test`・`lint`・`fmt`・`types`）と `[ci]`（`tools`）の節を認めてほしい。(3) `spec/wiki/e2e/` を第 17 章のセッションが編集してよいとしてほしい。(4) `ci_plan.py` の出力名に `wiki_dirs` を予約してほしい。
- 第 7〜12 章へ: 各実装の `app.toml` に `[check]` を書き、単体テストを最低 1 本置いてほしい。PHP・Ruby・Elixir の道具の版はその章で固定し、3.4 の表に知らせてほしい。
- 第 1 章へ: `freshness.json`（`[{id, state, checked_at, level, reason}]`）を進捗の島で読んでほしい。
- 第 14 章へ: `release.yml` の `deploy` に OIDC の `permissions: id-token: write` を足すのはそちらで行う。
- 第 15 章へ: axe のタグと許す `impact` の基準を決めてほしい。決まるまでは WCAG 2.2 AA の serious・critical を 0 とする。
- 第 21 章へ: デプロイの命令（wrangler など）を `deploy` ジョブに入れる形で用意してほしい。第 26 章へ: 負荷試験は CI に入れず、手動の workflow にするならこの章の書式に合わせる。
- 第 13 章へ: Schemathesis が見つけた 500 や、zizmor の指摘を演習の題材に使ってよい。

## 13. リスクと未決事項

- 視覚の回帰はフォントと描画の差で不安定になる。CI では外し、手元だけで比べる。CI でも回すなら基準の画像を CI で作る運用に変える。
- 言語が多いので、全体検査の matrix は 30 前後のジョブになる。非公開リポジトリの無料枠を超えるおそれがある（使用量は【未確認】）。`max-parallel` と毎週 1 回に絞る。
- `act` のホストのモードは手元の環境を書き換えうるので使わない。workflow の実際の動作は GitHub でしか確かめられない。
- PHP は手元に無い（README 3.1）。PHP の `[check]` は第 11 章が mise で入れるまで手元で通せない。
- Renovate の mise の lock の更新は mise 2026.7.12 以上が要る（手元 2026.10.13 で満たす）。
- ユーザーに聞くこと:
  1. GitHub Actions を回すか。回すなら GlobeMode と同じく main への push で回すか、PR にするか（第 0 章の問 1 と同じ。答えを共有する）。
  2. 依存の更新は Renovate（GitHub App の導入が要る）か、Dependabot（mise は対象外）か、どちらも使わず毎週の鮮度の検査だけにするか。
  3. サードパーティのアクション（mise-action、rust-cache など）をタグで指すか、コミットの SHA で固定するか（SHA なら Renovate に更新させる前提）。

## 14. 出典

確認日はすべて 2026-12-09。

- @playwright/test 1.65.2: <https://www.npmjs.com/package/@playwright/test>（`npm view`）
- @axe-core/playwright 4.14.1: <https://www.npmjs.com/package/@axe-core/playwright>（`npm view`）
- vitest 5.1.2・@biomejs/biome 2.6.10・renovate 45.24.7: <https://www.npmjs.com/package/vitest>、<https://www.npmjs.com/package/@biomejs/biome>、<https://www.npmjs.com/package/renovate>（`npm view`）
- pytest 9.2.0・ruff 0.17.6・mypy 2.4.1・ty 1.3.0・schemathesis 4.35.2: <https://pypi.org/project/pytest/> ほか同じ形の PyPI の JSON API
- actionlint v1.7.12（2026-03-30）: <https://github.com/rhysd/actionlint/releases>
- act v0.2.99（2026-11-28）: <https://github.com/nektos/act/releases>。手元 0.2.89 で `act -l` と `act -n -P …=-self-hosted` を試した
- zizmor v1.33.1（2026-11-22）: <https://github.com/zizmorcore/zizmor/releases>
- actions/checkout v7.0.1・actions/cache v6.1.0・actions/upload-artifact v7.0.2: <https://github.com/actions/checkout/releases>、<https://github.com/actions/cache/releases>、<https://github.com/actions/upload-artifact/releases>
- jdx/mise-action v5.6.0（2026-12-07）: <https://github.com/jdx/mise-action/releases>。dorny/paths-filter v4.0.3（比較のため）: <https://github.com/dorny/paths-filter/releases>
- キャッシュの上限 10 GB と 7 日での削除: <https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching>
- Renovate の mise の manager（`mise.lock` の更新、mise 2026.7.12 以上）: <https://docs.renovatebot.com/modules/manager/mise/>
- Dependabot の対応する ecosystem（uv はあり、mise は表に無い）: <https://docs.github.com/en/code-security/dependabot/ecosystems-supported-by-dependabot/supported-ecosystems-and-repositories>
- matrix のジョブ数の上限（256 と記憶）: 【未確認】
- PHP（Pest・PHPStan・Pint）、Ruby（RuboCop）、Elixir（Credo）、Go（golangci-lint）、cargo-nextest の版: 【未確認】（各言語の章が確かめる）
- 手本: GlobeMode の `doc/adr/0006-incremental-ci.md`、`.github/workflows/ci.yml`、`.github/scripts/ci_plan.py`（隣のリポジトリ）
