# 第 9 章 Rust のフレームワーク — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`run.py`・`app.toml`・mise）、第 2 章（`seed.json`）。第 5 章（レンダリング方式）と第 6 章（ORM とマイグレーション）を参照する。第 11 章（Laravel Rust）がこの章の 9.1 に依存する
- 見積もり: 節 7 個、セッション 7 回

## 1. ねらい

- tokio（非同期ランタイム）・tower（`Service` と `Layer`）・hyper・serde の層が、どのフレームワークの下にも敷かれていることが分かる。
- 同じ契約（L0〜L2）を 5 つのフレームワークで作り、ルーティング・状態の受け渡し・エラーの応答・ミドルウェアの書き方の違いを説明できる。
- DB の層の 4 方式（sqlx の非同期プール、rusqlite の同期 API を別スレッドで、SeaORM、Toasty）と、テンプレートの 4 方式（askama のコンパイル時、maud のマクロ、minijinja・Tera の実行時、Topcoat の `view!`）を比べられる。
- 「マイクロ（axum・actix-web・Rocket）」と「全部入り（Loco・Topcoat）」の分け方と、wasm を使わないサーバ側のリアクティブ（Topcoat）と wasm のフルスタック（Leptos・Dioxus）の違いが分かる。
- RAM 7 GB で Rust の Web アプリを複数ビルドする運用（workspace、共有の target、並列数）が分かる。

## 2. 範囲

- やること: `src/Rust/` の cargo workspace、契約の型と検証の共有 crate、5 実装の L0〜L2、各節の解説・小演習・カード、Leptos と Dioxus の位置づけの解説（実装なし）。
- やらないこと: L3〜L5（第 14・16・23 章）、Laravel Rust（第 11 章）、Leptos・Dioxus の実装、本番のデプロイ、Postgres（契約は SQLite）、`cargo deny` の CI 化（第 17 章に任せる）。
- 判断（Leptos・Dioxus）: **発展として解説で触れるだけにし、実装しない**。理由は、(1) どちらも次の大きな版の途中（Leptos 0.9.0-rc2、Dioxus 0.8.0-alpha.4）で API が動く、(2) wasm の target と専用の CLI（`cargo-leptos`・`dx`）のビルドが重く RAM 7 GB で 5 実装と並べにくい、(3) 契約は HTML のフォームと PRG が中心で、wasm の利点が出にくい。GlobeMode の `src/Rust/apps/experimental/{leptos,dioxus}/` を読み物として指す。

## 3. 節立て

版は crates.io で 2026-12-09 に確認。MSRV は crates.io の `rust_version`。手元の rustc は 1.99.1、現行の stable は 1.100.1（2026-11-27）。

| 節 | 作るもの | 学ぶこと（★ならではの学び） | 技術と版（MSRV） |
| --- | --- | --- | --- |
| 9.0 土台 | `src/Rust/Cargo.toml`（workspace）、`src/Rust/wiki-contract/`、mise の `[env]`・タスク | tokio・tower・serde・thiserror の役割、workspace と依存の共有 | tokio 1.54.1（1.85）、tower 0.5.3、tower-http 0.7.1、serde 1.0.230、thiserror 2.0.21、rusqlite 0.43.0（1.89）、sqlx 0.9.1（1.94） |
| 9.1 axum | `src/Rust/wiki-axum/` | ★ハンドラは extractor と `IntoResponse` の組で、ミドルウェアは tower の `Layer` そのもの（Laravel Rust の土台） | axum 0.8.9（1.80）、sqlx 0.9.1、askama 0.16.1（1.88） |
| 9.2 actix-web | `src/Rust/wiki-actix/` | ★ワーカーごとの単一スレッドのランタイムと、同期の DB を `web::block` で逃がす作法、`ResponseError` | actix-web 4.22.0（1.89）、rusqlite 0.43.0、maud 0.27.0 |
| 9.3 Rocket | `src/Rust/wiki-rocket/` | ★request guard（`FromRequest`・`FromForm`）で検証と CSRF を型に載せる。fairing と `Rocket.toml` | rocket 0.5.4（1.89）、rocket_db_pools 0.3.0（sqlx_sqlite）、rocket_dyn_templates 0.3.0（minijinja） |
| 9.4 Loco | `src/Rust/wiki-loco/` | ★Rails 流の規約と生成器（`loco new`、`cargo loco generate scaffold`）、環境ごとの設定、マイグレーション | loco-rs 1.4.0（1.94）・loco CLI 1.4.0、SeaORM 2.0.4（1.94）、Tera 2 |
| 9.5 Topcoat | `src/Rust/wiki-topcoat/` | ★全部サーバで描き、`$(...)` の式を JS に変換してリアクティブにする（wasm なし）。`#[shard]` で検索を即時に更新 | topcoat 0.12.1（**1.99**）、topcoat-cli 0.12.1、Toasty 0.12.0（1.95） |
| 9.6 まとめと発展 | `content/chapters/09-rust/` の比較表、Leptos・Dioxus の解説 | 5 実装の行数・ビルド時間・バイナリの大きさ・起動時間の比較、wasm のフルスタックとの違い | leptos 0.8.23、dioxus 0.7.10（実装しない） |

### 3.1 workspace と共有 crate（9.0）

- `src/Rust/Cargo.toml` を 1 つの workspace にし、`members = ["wiki-contract", "wiki-axum", "wiki-actix", "wiki-rocket", "wiki-loco", "wiki-topcoat"]`、`resolver = "3"`（MSRV を考えて依存を選ぶ）。共通の依存（tokio・serde・serde_json・thiserror・sqlx・rusqlite）は `[workspace.dependencies]` に置き、各 crate は `workspace = true` で受ける。lock は `src/Rust/Cargo.lock` の 1 つ。
- SQLite の C ライブラリ（`links = "sqlite3"`）は 1 つの lock に 1 版しか置けない。sqlx-sqlite 0.9.1 は libsqlite3-sys `>=0.30.1, <0.41.0`、rusqlite 0.43.0 と Toasty の SQLite ドライバは `^0.40` なので 0.40 系で揃う（確認済み）。揃わなくなった実装は `exclude` に移して独立の workspace にする。
- `wiki-contract`（ライブラリ）が持つもの: 契約の serde の型（`TermInput`・`Term`・`TermList`・`Problem`）、第 0 章 4.3 の検証（`fn validate(&TermInput) -> Vec<FieldError>`）、カンマ区切りのフォームの分解、LIKE のエスケープ、CSRF（double-submit cookie。`issue()` と定数時間の `verify()`）、`seed.json` の読み込み順（用語→関係）。SQL とルーティングとテンプレートは持たない（フレームワークごとの差を残す）。`cargo test -p wiki-contract` で `seed.test.json` に検索と関係の導出の規則を当てる。
- 各実装の `app.toml` は `setup = "cargo build -p wiki-<fw>"`、`start = "cargo run -q -p wiki-<fw>"`（`run.py` の起動待ち 60 秒にビルドを入れないため）。待ち受けは `PORT`・`WIKI_DB`・`WIKI_SEED`（Rocket は `ROCKET_PORT` に、Loco は設定の `server.port` に写す）。

### 3.2 RAM 7 GB でのビルド

- mise の `[env]`: `CARGO_BUILD_JOBS = "2"`（第 0 章が置く）に加え、`CARGO_TARGET_DIR` を main の `.git-worktree/target-shared` にする。worktree から main の場所は `git rev-parse --path-format=absolute --git-common-dir` の親で求める（mise の `{{ exec(...) }}` で書けるかは 9.0 で試し、駄目なら `mise.local.toml` にユーザーが絶対パスを書く）。
- 同じ target を使う cargo は互いにロックを待つ（`Blocking waiting for file lock`）。これを「5 つを同時にビルドしない」の仕組みとして使い、`cargo build --workspace` は打たない（タスク `rust:build <crate>` は 1 crate ずつ）。
- `[profile.dev] debug = "line-tables-only"`、`[profile.dev.package."*"] debug = false` でリンク時のメモリと target の大きさを減らす。release ビルドは 9.6 の比較のときだけ、1 crate ずつ。
- ビルドの前に `free -m` の available が 2500 MB 未満なら、他のアプリ（Node の dev サーバなど）を止めてから始める。Loco と Topcoat は依存が多いので、初回は `CARGO_BUILD_JOBS=1` も試し、時間とピークの RSS（`/usr/bin/time -v` の Maximum resident set size）を作業記録に残す。
- rust は mise の `[tools]` に `rust = "1.100.1"` を足す（Topcoat の MSRV が 1.99 で、次の版で上がる見込みのため余裕を持たせる）。

### 3.3 各節の作り（9.1〜9.5 共通の手順）

1. `cargo new --lib`／`--bin` か、Loco・Topcoat は公式の生成器（`loco new`、`topcoat new wiki-topcoat --minimal`）で雛形を作り、workspace に入れる。
2. L0 → L1 → L2 の順に、1 レベルごとに `mise run wiki:test src/Rust/wiki-<fw>` を通してからコミットする。
3. エラーは 1 つの enum（`AppError`）にまとめ、そのフレームワークの仕組み（axum の `IntoResponse`、actix の `ResponseError`、Rocket の `Responder` と catcher、Loco の `loco_rs::Error`、Topcoat の `Result`）で RFC 9457 に写す。
4. CSRF は `wiki-contract` の関数を、そのフレームワークのミドルウェアの形で差し込む（axum は `middleware::from_fn`、actix は `wrap_fn`、Rocket は request guard、Loco は axum の layer、Topcoat は `#[layer]`）。この差し込み方の比較を 9.6 の表に入れる。
5. Topcoat は既定の `OriginPolicy`（Origin の検査）で CSRF を守るが、契約はトークンと 403 を求める。トークンを足し、`OriginPolicy` は残す（両方を解説する）。
6. README（起動・試験・ライセンスの行）、`app.toml`、解説の原稿、小演習、カードを同じセッションで書く。

## 4. 共通お題との関係

5 実装とも L0〜L2 を作る。L3 以降は作らない。第 16 章が L4 の代表を選ぶときの候補として、Topcoat（`live!`・`#[shard]`・SSE・WebSocket を持つ）と axum を推す。`body` のエスケープは askama・maud・minijinja・Tera・`view!` の既定の自動エスケープに任せ、`|safe` や `PreEscaped` を使わないことを各節で確かめる。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| wiki-axum | tower の Layer と extractor で組む、Rust の Web の基本形。Laravel Rust の土台。 | `/terms/http`（第 0 章の `thumb`） |
| wiki-actix | ワーカーごとのランタイムと web::block で同期の SQLite を扱う actix-web 版。 | 同上 |
| wiki-rocket | request guard と fairing で、検証と CSRF を型に載せる Rocket 版。 | 同上 |
| wiki-loco | Rails 流の生成器と SeaORM で、規約に沿って作る Loco 版。 | 同上 |
| wiki-topcoat | wasm なしでサーバからリアクティブにする Tokio 製の新しいフレームワーク版。 | 同上 |

章のカード「Rust のフレームワーク」のサムネイルは 9.6 の比較表。島の案: 5 実装の比較表（行数・ビルド時間・バイナリ・起動時間。9.6 の JSON から描く）。

## 6. 用語の候補

`tokio`、`async-runtime`（非同期ランタイム）、`work-stealing`（ワークスティーリング）、`tower`、`tower-service`、`tower-layer`、`hyper`、`serde`、`extractor`（抽出子）、`into-response`、`axum`、`actix-web`、`rocket`、`request-guard`、`fairing`、`loco`、`topcoat`、`toasty`、`sqlx`、`rusqlite`、`sea-orm`、`connection-pool`（接続プール）、`spawn-blocking`、`askama`、`maud`、`minijinja`、`tera`、`compile-time-template`（コンパイル時テンプレート）、`thiserror`、`cargo-workspace`、`msrv`、`proc-macro`（手続き的マクロ）、`double-submit-cookie`、`origin-check`、`server-side-reactivity`、`leptos`、`dioxus`、`hydration`。

関係の例: `axum` prerequisite `tower`／`tower-layer` broader `tower`／`topcoat` related `toasty`／`maud` alternative `askama`／`double-submit-cookie` broader `csrf-token`。

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12。1 節あたり 5〜6 枚と 9.0・9.6 で 10 枚）。

```yaml
- id: Z-RS09-001
  text: axum のミドルウェアは tower の [[Layer]] として書き、ルータに `.layer()` で重ねる。
- id: Z-RS09-002
  text: actix-web で同期の rusqlite を呼ぶときは、ワーカーを止めないよう [[web::block]] で別スレッドに渡す。
- id: Z-RS09-003
  text: Rocket でリクエストから値を取り出し、失敗なら処理に入らせない型の仕組みを request [[guard]] という。
- id: S-RS09-001
  question: Topcoat が標準で使う ORM は[[]]である。
  choices: ["Toasty", "SeaORM", "Diesel", "sqlx"]
  answer: 1
- id: S-RS09-002
  question: Loco がモデルとマイグレーションに使う ORM は[[]]である。
  choices: ["SeaORM", "Toasty", "Diesel", "rusqlite"]
  answer: 1
```

## 8. 小演習の案

1. （axum）`tower_http::trace::TraceLayer` を足し、1 リクエストごとのログに状態コードと所要時間が出ることを確かめる。`.layer()` の順を入れ替えて、ログに出る状態コードの変化を説明する。
2. （actix-web）`web::block` を外して rusqlite を直接呼び、`ab` か `hey` を使わずに `curl` を 20 本並列に投げて応答時間の伸びを比べる（`HttpServer::workers(1)` にして差を見やすくする）。
3. （Rocket）`summary` の長さの検査を `#[field(validate = len(1..=200))]` に移し、`wiki-contract` の検査と同じエラーコードを返すように写す。
4. （Loco）`cargo loco generate migration` で `terms` に `views INTEGER` を足し、詳細を開くたびに増やす。マイグレーションを戻す手順も書く。
5. （Topcoat）一覧の検索を `#[shard]` にして、入力のたびに結果だけが差し替わるようにする。JS を切った状態でも `GET /terms?q=` で動くことを確かめる。

解答例は `content/chapters/09-rust/exercises/` に差分で置く。

## 9. 前提と環境

- 要るツール: rust 1.100.1（mise の `[tools]`、rustup 経由）、`loco` CLI 1.4.0 と `topcoat-cli` 0.12.1（`cargo install --locked`。mise の `cargo:` バックエンドで `"cargo:loco" = "1.4.0"`・`"cargo:topcoat-cli" = "0.12.1"` と固定する）、Hurl（第 0 章）。sqlx-cli と sea-orm-cli は入れない（実行時のクエリと Loco の生成器で足りる。`sqlx::query!` のコンパイル時検査は演習の話題にだけする）。
- RAM 7 GB: 3.2 のとおり。`cargo install` も 1 本ずつ `CARGO_BUILD_JOBS=2` で入れる。アプリは同時に 1 個だけ起動する。ディスクは手元に 668 GB の空きがあり問題ない。
- エージェントができること: mise での導入、`cargo build`・`cargo test`・`cargo clippy`・`cargo fmt`・`topcoat fmt`、`mise run wiki:test`、ファイルの作成とコミット。
- ユーザーが行うこと: mise の `{{ exec }}` が使えなかったときの `mise.local.toml` への絶対パスの記入、ビルドがメモリ不足で落ちたときに WSL の `.wslconfig`（`memory=`・`swap=`）を Windows 側で増やすかどうかの判断。クラウド・sudo・課金の操作はこの章には無い。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `rust-workspace` | 9.0 | 第 0 章の 0.4 のあと。単独 |
| 2 | `wiki-axum` | 9.1 | 1 のあと。単独（以降の型の手本になる。第 11 章の前提） |
| 3 | `wiki-actix` | 9.2 | 2 のあと。4 と並行できる（ビルドは target のロックで順番になる） |
| 4 | `wiki-rocket` | 9.3 | 2 のあと。3 と並行できる |
| 5 | `wiki-loco` | 9.4 | 3・4 のどちらかが終わってから（重いビルドを 2 本重ねない） |
| 6 | `wiki-topcoat` | 9.5 | 2 のあと。5 と重ねない |
| 7 | `rust-compare` | 9.6 | 2〜6 のあと。release ビルドを 1 個ずつ |

各セッションは `src/Rust/Cargo.toml` の `members` と `Cargo.lock` を触る。並行した 2 本の lock が衝突したら、後から入る側が main を取り込み、`Cargo.lock` は main の側を採ってから自分の crate で `cargo build -p wiki-<fw>` をやり直す（`cargo generate-lockfile` で全体を作り直さない）。

## 11. 完了の定義

- 9.0: `cargo test -p wiki-contract` が通る。`cargo tree -i libsqlite3-sys --workspace` が 1 版だけ。`mise env` の `CARGO_TARGET_DIR` が 2 つの worktree で同じパスを指す。
- 9.1〜9.5: `mise run wiki:test src/Rust/wiki-<fw>` が L2 を出す（`spec/wiki/results/wiki-<fw>.json`）。`cargo clippy -p wiki-<fw> -- -D warnings` と `cargo fmt -p wiki-<fw> --check` が通る（9.5 は `topcoat fmt --check` も）。`mise run wiki:thumb` の PNG がある。README に起動・試験・ライセンスの行がある。`grep -rn "PreEscaped\|| *safe" src/Rust/wiki-<fw>/` が 0 件（エスケープを外していない）。
- 9.6: 比較表の JSON（`content/chapters/09-rust/compare.json`。行数は `tokei` を使わず `wc -l src/**/*.rs` とテンプレートの合計、ビルド時間とピーク RSS は `/usr/bin/time -v`、バイナリは release の大きさ、起動は `/healthz` が 200 を返すまでの秒）が 5 実装分そろう。
- 全節: `mise run md:lint` の警告 0、カードの検証の ERROR 0、作業記録に初回ビルドの時間とピーク RSS を記録。

## 12. 他章との分担と依頼

- 第 0 章へ: `app.toml` の `setup` を `run.py test` が起動待ちの前に実行することを確定してほしい（Rust の初回ビルドが 60 秒を超えるため）。`wiki:all` の順番実行の中で Rust の実装を続けて回すときも `setup` を毎回走らせてよい（2 回目からは数秒）。
- 第 0 章へ: `CARGO_TARGET_DIR` を mise の `[env]` に足すのはこの章の 9.0 が行う（第 0 章 3.2 の記述どおり）。
- 第 6 章へ: sqlx・rusqlite・SeaORM・Toasty の 4 方式を ORM の比較の例として使ってほしい。この章は使い方までにし、ORM の一般論は第 6 章に任せる。
- 第 11 章へ: 9.1 は axum 0.8.9・tokio 1.54.1 で作る。Laravel Rust が要る axum の版が違うなら知らせてほしい。`wiki-axum` を「素の axum」の比較相手として使ってよい。
- 第 13 章へ: CSRF のトークン方式（double-submit）と Origin の検査（Topcoat の `OriginPolicy`）の違いを、守りの一般論の例として引いてほしい。
- 第 16 章へ: L4 の代表の候補に Topcoat（`live!`・`#[shard]`・SSE）を推す。
- 第 26 章へ: 9.6 の `compare.json` を全言語の比較表に取り込んでほしい（測り方は第 26 章が揃える）。

## 13. リスクと未決事項

- Topcoat は README に「Early-stage and experimental. Expect breaking changes.」とあり、7 月の発表から 0.8 → 0.12 と月 1〜2 回の破壊的な版上げが続いている。`topcoat = "=0.12.1"` で固定し、節の冒頭に確認日を書く。版の間で feature が消えている（0.11 → 0.12 で `sse`・`tailwind` が一覧から消えた）ので、使う feature は 9.5 の開始時に docs.rs で確かめ直す。
- Topcoat の MSRV は 1.99 で、手元の 1.99.1 とちょうど同じ。次の版で 1.100 以上になると手元では入らないので、mise で 1.100.1 に上げる（3.2）。
- Topcoat の README のロードマップでは検証（Validations）がまだ無い。検証は `wiki-contract` の関数で行う。
- Loco 1.4.0 は依存が多く、初回のビルドのピーク RSS が 7 GB に近づくおそれがある【未確認】。超えたら `CARGO_BUILD_JOBS=1` にし、それでも駄目なら Loco だけ `default-features = false` の最小構成で SeaORM を手で足す。
- Rocket は 0.6.0-rc.1（2026-11-21、MSRV 1.95）が出ている。この章は安定版の 0.5.4 で作り、0.6 の変更点は 9.3 の解説で一段落だけ触れる。
- 1 つの workspace・1 つの lock は、Loco や Topcoat の版上げが他の実装の lock を動かす。衝突が続くなら、その実装だけ GlobeMode と同じ独立の workspace に戻す（target の共有は残す）。
- ユーザーに聞くこと:
  1. Rust の 5 実装を 1 つの cargo workspace にまとめてよいか（GlobeMode はアプリごとに独立の workspace だった）。
  2. Leptos と Dioxus は実装せず解説だけにする判断でよいか。
  3. mise の Rust を 1.100.1 に上げてよいか（手元は 1.99.1）。

## 14. 出典

確認日はすべて 2026-12-09。crates.io の版と MSRV は `https://crates.io/api/v1/crates/<name>` の `max_stable_version`・`max_version`・`rust_version`。

- axum 0.8.9: <https://crates.io/crates/axum>。axum 0.8.0 の告知: <https://tokio.rs/blog/2025-01-01-announcing-axum-0-8-0>
- actix-web 4.22.0（2026-12-08）: <https://crates.io/crates/actix-web>
- rocket 0.5.4（2026-11-19）と 0.6.0-rc.1（2026-11-21）: <https://crates.io/crates/rocket>。rocket_db_pools 0.3.0・rocket_dyn_templates 0.3.0（2026-11-18）: <https://crates.io/crates/rocket_db_pools>、<https://crates.io/crates/rocket_dyn_templates>。0.6 の変更点の公式のリリースノートは【未確認】
- loco-rs 1.4.0（2026-11-30）と依存（axum ^0.8.1、sea-orm ^2.0、sqlx ^0.9、tera ^2.1、validator ^0.20）: <https://crates.io/crates/loco-rs>
- Topcoat 0.12.1（2026-11-10、MIT、MSRV 1.99）: <https://crates.io/crates/topcoat>、<https://docs.rs/topcoat/latest/topcoat>。README（実験段階の注意、ロードマップ）: <https://github.com/tokio-rs/topcoat>。`llms.txt`（`OriginPolicy`、本文の上限 2 MiB、`topcoat new --minimal`）: <https://raw.githubusercontent.com/tokio-rs/topcoat/refs/heads/main/llms.txt>
- Topcoat の発表（2026-07-22）: <https://tokio.rs/blog/2026-07-22-announcing-topcoat>。続報（2026-09-24）: <https://tokio.rs/blog/2026-09-24-topcoat-server-applications>（本文は未読）
- Toasty 0.12.0（MSRV 1.95）: <https://crates.io/crates/toasty>。公開の告知（2026-04-03）: <https://tokio.rs/blog/2026-04-03-toasty-released>
- tokio 1.54.1・tower 0.5.3・tower-http 0.7.1・serde 1.0.230・thiserror 2.0.21: 各 crates.io のページ
- sqlx 0.9.1（libsqlite3-sys `>=0.30.1, <0.41.0`）・rusqlite 0.43.0（libsqlite3-sys `^0.40`）・sea-orm 2.0.4: 各 crates.io の dependencies API
- askama 0.16.1・maud 0.27.0（2025-02-02、MSRV の記載なし）・minijinja 3.1.0: 各 crates.io のページ
- leptos 0.8.23（0.9.0-rc2）・dioxus 0.7.10（0.8.0-alpha.4）: <https://crates.io/crates/leptos>、<https://crates.io/crates/dioxus>
- Rust の現行 stable 1.100.1（2026-11-27）: <https://static.rust-lang.org/dist/channel-rust-stable.toml>
- 手本: GlobeMode の `doc/web-apps.md` と `src/Rust/apps/web-{axum,actix,rocket,loco}/`（隣のリポジトリ）
