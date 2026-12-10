# 第 11 章 Laravel（PHP・Go・Rust） — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`app.toml`・`wiki:test`）、第 9 章（axum と tokio）、第 10 章（net/http）。第 6 章（ORM とマイグレーション）は読むと理解が早い
- 見積もり: 節 4 個、セッション 4 回（ベータの更新に追従する予備 1 回を別に見込む）

## 1. ねらい

- Laravel の考え方（規約で置き場所を決める、全部入り、ルーティング・検証・モデル・マイグレーション・テンプレート・CLI・キュー・Inertia）を、PHP 版で一通り体験して説明できる。
- 同じ思想を Go と Rust がそれぞれどう表すか（動的なサービスコンテナと Facade ↔ `context.Context` と明示の `services.go` ↔ マクロと型）を、同じ用語集 Wiki のコードで見比べられる。
- Laravel Go が `net/http`（第 10 章）を、Laravel Rust が axum と tokio（第 9 章）を、どう包んでいるか（何を隠し、何をそのまま見せるか）が分かる。
- フレームワークの既定（419・302 で戻す・`/up`・Postgres が既定）と共通の契約（403・422・`/healthz`・SQLite）の差を、どこで吸収するかを判断できる。
- ベータ（0.x）を教材に使うときの版の固定、確認日、壊れたときの扱いが分かる。

## 2. 範囲

- やること: 3 実装で共通お題の L0〜L2、3 実装の対応表、Laravel の考え方の解説、小演習、カード。
- やらないこと: 認証（スターターキット・Sanctum・ソーシャルログイン。第 14 章）、Reverb と放送（第 16 章）、ワークフロー・メール・OpenTelemetry（解説で名前だけ触れる。観測は第 26 章）、Laravel Cloud へのデプロイ（クラウドはユーザーの領分で、この章では扱わない）、Livewire、Octane。
- Inertia と React は契約の画面に使わない（4 を参照）。キューは L2 の外の小演習で 1 回だけ使う。

## 3. 節立て

版はすべて 2026-12-09 に確認。

| 節 | 作るもの | 学ぶこと | 使う技術と版 |
| --- | --- | --- | --- |
| 11.1 Laravel PHP | `src/PHP/wiki-laravel/`（`laravel new --php` の雛形から Vite・React を外し、Blade だけにする） | ルート定義、FormRequest、Eloquent のモデルと関連、マイグレーション、シーダ、Blade、Artisan のコマンド自作、例外の描画で 419→403 と 422 の形を直す | PHP 8.5（php.new の静的バイナリ。要件は `^8.3`）、laravel/framework v13.46.0（2026-12-08）、雛形 laravel/laravel v13.11.0、Laravel CLI 0.5.2（2026-12-07）、Pint |
| 11.2 Laravel Go | `src/Go/wiki-laravel-go/`（`laravel new --go`。Go のモジュール名は常に `app`） | `routes/web.go`・`routes/api.go`、`r.Validate[T]()` と `Rules`、構造体タグのモデル、Go 関数のマイグレーション、`html/template` のビュー、`http.Handler` としてのアプリ、`services.go` | Laravel Go v0.3.0（モジュール `go.laravel.com`、2026-12-08）、Go 1.27 以上（手元 1.27.4 は満たす）、SQLite は modernc.org/sqlite v1.62.0（cgo 不要） |
| 11.3 Laravel Rust | `src/Rust/wiki-laravel-rust/`（`laravel new --rust`。ライブラリ名は常に `app`） | `src/routes/web.rs`、`#[laravel::input]` と `#[validate]`、`#[model]` と `#[has_many]`、コンパイルして埋め込むマイグレーション、`db::query!`、axum の Router と tokio の上に何が載るか | crate `laravel-rust` 0.3.0（2026-12-08、rust-version 1.99、edition 2024）、axum 0.8、tokio 1、ビューは minijinja 2、SQLite は rusqlite 0.43（`bundled`、C コンパイラが要る）。手元 rustc 1.99.1 は満たす |
| 11.4 対応表と解説 | `content/chapters/11-laravel/`（解説・対応表・小演習）、`content/cards/11-laravel/`、用語 | 同じ機能の 3 通りの書き方、無い機能、行数・ビルド時間・起動時間・RSS の実測 | 11.1〜11.3 の成果物、`tokei`【未確認: 導入の有無は第 26 章と合わせる】、`/usr/bin/time -v` |

対応表の骨格（11.4 で実コードの行番号つきに仕上げる。下の Go・Rust の欄は公式の文書から。細部は実装で確かめる）。

| 機能 | Laravel PHP | Laravel Go | Laravel Rust |
| --- | --- | --- | --- |
| 土台 | PHP の要求ごとの実行（`artisan serve` は組み込みサーバ） | 標準の `net/http`、要求ごとに goroutine | axum と tokio、全体が async |
| ルート | `routes/web.php`・`api.php` | `routes/web.go`・`api.go`、`model.FromRoute[T]` | `src/routes/web.rs`・`api.rs`、`route!` マクロで URL をコンパイル時に検査 |
| 検証 | FormRequest の `rules()` | 構造体＋`Rules` メソッド、`web.Fail(err)` | `#[laravel::input]`＋`#[validate]`、認可の宣言が無いとコンパイルが通らない |
| モデル | Eloquent（遅延読み込みあり） | 構造体タグ、`With` で先に読む。誤った列名はテストで panic | `#[model]`、列名と型をコンパイル時に検査、遅延読み込みなし |
| マイグレーション | PHP ファイル、実行時に読む | Go 関数、バイナリに埋め込む | Rust ファイル、バイナリに埋め込む |
| テンプレート | Blade | `html/template`（バイナリに埋め込む） | minijinja（Jinja 系） |
| CLI | `php artisan` | `laravel`（アプリをビルドしてからコマンドを渡す） | 同左 |
| 依存の注入 | サービスコンテナと Facade | `services/services.go` で明示、`services.From(ctx)` | `Inject<T>` |
| 既定の DB | SQLite | PostgreSQL | PostgreSQL |
| 健康確認 | `/up` | `/up` | `/up` |

## 4. 共通お題との関係

3 実装とも L0〜L2 まで作る。契約は第 0 章の 4.1〜4.7 に従う。Laravel 固有の差の吸収を次に決める。

- 起動: `app.toml` の `start` で、`WIKI_DB` を各実装の DB 設定に渡し、マイグレーション → 初期データの投入（`WIKI_SEED`、`terms` が空のときだけ）→ `127.0.0.1:$PORT` で待つ、を順に行う。
  - PHP: `config/database.php` の sqlite の `database` を `env('WIKI_DB')` にし、`php artisan migrate --force && php artisan wiki:seed && php artisan serve --host=127.0.0.1 --port=$PORT`。
  - Go: `DATABASE_URL=sqlite:$WIKI_DB`、`bootstrap/app.go` の `Drivers` を `sqlite.Driver` に替えて `go mod tidy`。ビルド済みバイナリのサブコマンドで migrate・seed・serve を行う（名前と `PORT` の渡し方は【未確認】。最初に `laravel list` と `laravel serve --help` で確かめる）。
  - Rust: `Cargo.toml` の `database-postgres` を `database-sqlite` に替え、`DATABASE_URL=sqlite://$WIKI_DB?mode=rwc`。起動はビルド済みバイナリ（ポートの渡し方は Go と同じく【未確認】）。
- `/healthz`: 各フレームワークの `/up` は残し、契約の `/healthz` を別に足す。
- HTML の画面は、サーバで描くテンプレート（Blade・`html/template`・minijinja）で作る。雛形の Inertia と React は、契約の XPath が最初の HTML に中身を見つけられないので使わない。Vite も外し、`spec/wiki/assets/wiki.css` を `public/` に写して直接読む（外部 CDN なし）。
- 検証の失敗: Laravel の既定（302 で戻してセッションにエラー）をやめ、422 でフォームを再表示し `<ul id="errors">` に `data-field`・`data-code` を出す。コードの名前（`required`・`too_long` など）は規則ごとに対応表を作って写す。
- CSRF: PHP は 419 を例外の描画で 403 に直す。`/api/*` は CSRF の外に置き、`Content-Type` が JSON でなければ 415 を返すミドルウェアを足す。Go と Rust の CSRF の既定の状態コードと除外の書き方は【未確認】（文書の `csrf` の節を最初に読む）。
- JSON のエラー: Laravel の既定（`{"message","errors":{…}}`）を RFC 9457 の形に直す描画を各実装に 1 つ置く。
- テーブル: 契約の `schema.sql` と同じ 4 表を各フレームワークのマイグレーションで作る。`STRICT` を書けない場合は書かず、その差を 11.4 の対応表に残す。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイル |
| --- | --- | --- |
| Laravel（PHP・Go・Rust） | 同じ Laravel の思想を PHP・Go・Rust の 3 つで書き、用語集 Wiki で書き方の違いを見比べる章。 | 対応表の一部 |
| wiki-laravel | Laravel 13 と Blade、Eloquent で作った用語集 Wiki。規約で置き場所が決まる全部入りの書き方を見る。 | `/terms/http`（`wiki:thumb`） |
| wiki-laravel-go | 2026-12 に出た Laravel Go のベータで作った用語集 Wiki。net/http の上に何が載るかを見る。 | 同上 |
| wiki-laravel-rust | 2026-12 に出た Laravel Rust のベータで作った用語集 Wiki。axum と tokio の上でマクロが型を検査する。 | 同上 |

`app.toml` の `tags` は `["php","laravel","mpa"]`・`["go","laravel","beta","mpa"]`・`["rust","laravel","beta","mpa"]`。島の案: 対応表の「機能」を選ぶと 3 列のコード片が切り替わる表（静的な JSON から。第 1 章の島の仕組みに乗せる）。

## 6. 用語の候補

`laravel`、`laravel-go`、`laravel-rust`、`php`、`composer`、`packagist`、`artisan`、`laravel-cli`、`eloquent`（Eloquent ORM）、`active-record`（アクティブレコード）、`orm`、`database-migration`（マイグレーション）、`seeder`（シーダ）、`blade`、`minijinja`、`go-html-template`（Go の html/template）、`form-request`（フォームリクエスト）、`route-model-binding`（ルートモデル結合）、`mass-assignment`（一括代入）、`service-container`（サービスコンテナ）、`facade`（Facade）、`dependency-injection`（依存性の注入）、`middleware`、`n-plus-one-query`（N+1 問題）、`eager-loading`（先読み）、`job-queue`（ジョブキュー）、`inertia`（Inertia.js）、`vite`、`procedural-macro`（手続きマクロ）、`convention-over-configuration`（設定より規約）、`batteries-included`（全部入り）、`beta-release`（ベータ版）、`semver-zero`（0.x の版の約束）、`static-binary`（静的バイナリ）、`frankenphp`、`http-419`、`health-check`（健康確認）。

関係の例: `eloquent` broader `orm`／`eloquent` related `active-record`／`laravel-go` prerequisite `net-http`（第 10 章の語）／`laravel-rust` prerequisite `axum`（第 9 章の語）／`eager-loading` related `n-plus-one-query`。

## 7. Anki のカードの例

目標 30 枚（穴埋め 20、穴埋め選択 10）。

```yaml
- id: Z-LV-001
  text: Laravel PHP で CSRF のトークンが合わないときの既定の状態コードは [[419]] である。
- id: Z-LV-002
  text: Laravel Rust は Web の土台に axum と非同期ランタイムの [[tokio]] を使う。
- id: Z-LV-003
  text: Laravel Go の SQLite のドライバは cgo の要らない [[modernc.org/sqlite]] の上に作られている。
- id: S-LV-001
  question: Laravel の新しい CLI でアプリを作るとき、Go を選ぶ旗は[[]]である。
  choices: ["--go", "--golang", "--lang=go", "--template=go"]
  answer: 1
- id: S-LV-002
  question: Laravel PHP でフォームの検証規則をまとめて置くクラスは[[]]である。
  choices: ["FormRequest", "Middleware", "ServiceProvider", "Facade"]
  answer: 1
```

## 8. 小演習の案

1. wiki-laravel の一覧で、関係を `with()` を付けずに読むよう変え、クエリのログで N+1 が出ることを確かめてから戻す。Go と Rust では同じことが書けない（先に読まないと値が無い）ことを確かめる。
2. 3 実装の `title` の上限を 100 から 80 に変え、`wiki:test` の L2 が落ちる箇所と、直す場所が 3 言語でどこにあるかを並べる（契約は戻す）。
3. wiki-laravel で用語の更新のたびにジョブ（`updated_at` をログに書くだけ）をデータベースのキューに積み、`php artisan queue:work --once` で処理する。
4. wiki-laravel-rust の `route!` マクロで作った URL のハンドラ名をわざと間違え、コンパイルエラーの文言を読む。Go の `web.RedirectRoute` の名前違いが実行時にどう出るかと比べる。
5. wiki-laravel-go の 1 ルートを、Laravel を通さない素の `http.HandlerFunc` に置き換えて動くことを確かめる（第 10 章とのつながり）。

## 9. 前提と環境

| 道具 | 版（2026-12-09） | 入れ方 | sudo |
| --- | --- | --- | --- |
| PHP と Composer | PHP 8.5 の静的バイナリ（Herd Lite） | 第 1 案: php.new のスクリプト（`~/.config/herd-lite/bin` に php・composer・laravel を置き、シェルの設定に PATH を足す）。第 2 案: 同じバイナリ `https://download.herdphp.com/herd-lite/linux/x64/8.5/php` を mise の `http:` バックエンドで固定する（書き方は【未確認】）。第 3 案: FrankenPHP v1.14.1 の静的バイナリの `php-cli`（同梱の拡張に pdo_sqlite があるかは【未確認】） | 不要 |
| mise の `php` | 8.6.0 まで | vfox-php はソースからビルドし、`libxml2-dev`・`libssl-dev` などを apt で要求する。手元に `/usr/include/openssl` が無いので採らない | 要る |
| Laravel CLI | 0.5.2（laravel/cli-releases） | `curl -fsSL https://laravel.com/install.sh \| sh`（`~/.laravel/bin`）。mise の `github:laravel/cli-releases` で 0.5.2 に固定できるかを最初に試す【未確認】 | 不要 |
| Go | 1.27.4 | mise（手元に 1.27.2 と 1.27.4。既定の版が未設定なので `mise.toml` に書く） | 不要 |
| Rust | 1.99.1 | 第 9 章の設定に従う | 不要 |
| Node | 26 | 雛形の `npm install` に要る。Vite を外したあとは不要 | 不要 |
| C コンパイラ | `/usr/bin/cc` あり | rusqlite の `bundled` が使う | 不要 |

- エージェントができること: 上の表の sudo 不要の導入、雛形の生成、実装、`wiki:test`、計測。
- ユーザーが行うこと: php.new を採るならシェルの設定ファイルの変更を承認する（13 の問 1）。mise の `php` を使うなら apt での依存の導入。Laravel Cloud には触れない。
- RAM 7 GB: Laravel Rust は依存が多い（aws-sdk・redis・mysql_async など。使わない feature を外す）。`CARGO_BUILD_JOBS=4`、target は第 9 章と共有し、Rust のビルド中はほかの実装を起動しない。PHP の `artisan serve` は 1 プロセスで足りる。
- ベータの扱い: `laravel-rust = "=0.3.0"`、`go.laravel.com v0.3.0`、CLI 0.5.2 に固定し、解説の冒頭に固定した版と「確認日 2026-12-09」を書く。0.x の minor の更新は API を壊しうる（公式の UPGRADE.md）。

## 10. セッション分割

| 順 | `<topic>` | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `laravel-php` | 11.1 | 第 0 章の 0.4 のあと。最初に単独（Laravel の慣習を先に掴み、ほかの 2 つの手本にする） |
| 2 | `laravel-go` | 11.2 | 1 のあと。第 10 章の `wiki-nethttp` が先にあると比べやすい。3 と並行できる |
| 3 | `laravel-rust` | 11.3 | 1 のあと。第 9 章の `wiki-axum` が先にあると比べやすい。Rust のビルドを伴うほかのセッションとは並行しない |
| 4 | `laravel-compare` | 11.4 | 1〜3 のあと |
| 予備 | `laravel-beta-bump` | 11.2・11.3 の版上げ | 1.0 または次の minor が出て、ユーザーが追従を決めたとき |

各セッションの最初の 30 分で、雛形の生成（`laravel new wiki-laravel-go --go` などを作業ディレクトリの外で作って必要な物だけ写す）、DB を SQLite に替えて `laravel migrate` が通ること、ポートの渡し方を確かめ、作業記録に書く。

## 11. 完了の定義

- 11.1〜11.3: `mise run wiki:test <dir>` が L2 を出す。終了後に `PORT` で待つプロセスが残らない。`wiki:thumb <dir>` の PNG がある。
- 11.1: `vendor/bin/pint --test` が終了コード 0。`composer.lock` をコミットし、`vendor/` はコミットしない。
- 11.2: `gofmt -l .` の出力が空、`go vet ./...` が終了コード 0、`go.mod` に `go.laravel.com v0.3.0`。
- 11.3: `cargo fmt --check` と `cargo clippy --all-targets -- -D warnings` が終了コード 0、`Cargo.lock` の `laravel-rust` が 0.3.0。
- 11.2・11.3: リポジトリに `.env` が無い（`APP_KEY` を含むため。`.env.example` だけを置く）。
- 11.4: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。対応表の全行に 3 実装のファイルと行が書いてある（無い機能は「無し」と理由）。カードの検証の ERROR が 0 件。`mise run md:lint` の警告 0。
- 保留の条件: 固定した版で、フレームワーク側の不具合（公式リポジトリの issue で確かめたもの）のために L2 の項目が 2 セッションかけても通らないときは、`app.toml` の `state = "wip"` のまま、通った最高のレベルと issue の URL を解説に書いて節を保留にする。同じ版で通らない項目を回避のために契約から外すことはしない。

## 12. 他章との分担と依頼

- 第 0 章へ: `app.toml` の `[run]` に、ビルド（`setup`）の時間の上限を書く欄があると助かる（Laravel Rust の初回ビルドが長い見込み【未確認】）。`run.py` の起動待ち 60 秒は `setup` を含めない前提でよいか確かめたい。
- 第 9 章へ: Rust の target の共有の場所と `CARGO_BUILD_JOBS` の値を決めてほしい。用語 `axum`・`tokio` の slug を使わせてほしい。
- 第 10 章へ: 用語 `net-http` の slug を使わせてほしい。`wiki-nethttp` のハンドラの形（`http.Handler`）を対応表で引用する。
- 第 6 章から受け取るもの: ORM・アクティブレコード・マイグレーションの一般論（この章は Laravel 流の差に絞る）。
- 第 14・16 章へ: Laravel の認証と Reverb を代表に使うかの判断材料として、この章の対応表を渡す。
- 第 26 章へ: 11.4 の計測（行数・ビルド時間・起動時間・RSS）を全実装の比較表に渡す。測り方はそちらに合わせる。

## 13. リスクと未決事項

- ベータの API が 0.x の minor で壊れる。固定と保留の条件（11）で受ける。公式は「ほぼ機能は揃い、残りの差は数週間で埋める」としており、版が速く進む（Rust は 11-30 から 12-08 までに 9 版）。
- Laravel Rust の依存の多さとビルドの重さ。使わない feature を外せるかは【未確認】。
- Go・Rust の CSRF とエラー描画の差し替え口が文書どおりに使えるかは【未確認】。差し替えられない場合は、契約の例外（Laravel の 419）を第 0 章に相談する前に、ミドルウェアで包んで直す。
- 新しい CLI の `laravel new` は frontend の依存を自動で入れ、更新を勧めてくる。`LARAVEL_CLI_DISABLE_UPDATE=1` で止める。
- ユーザーに聞くこと:
  1. PHP を php.new（sudo 不要、`~/.config/herd-lite/bin` に置きシェルの設定に PATH を足す）で入れてよいか。それとも apt で依存を入れて mise の `php` に揃えるか。
  2. ベータの版上げに追従するか（予備セッションを使うか）、教材は 0.3.0 で固定して確認日を示すだけにするか。
  3. 3 実装のうち 1 つで Inertia と React の画面も作るか（契約の外の演習。Node が要る）。

## 14. 出典

確認日はすべて 2026-12-09。

- Introducing Laravel Rust（2026-12-01、Taylor Otwell）: <https://laravel.com/blog/introducing-laravel-for-rust>
- Introducing Laravel Go（2026-12-02、Taylor Otwell）: <https://laravel.com/blog/introducing-laravel-for-go>
- A letter to the Laravel community（2026-12-01。PHP 版は保守だけにならないと明言。この時点の文面は「PHP と Rust」で Go に触れない）: <https://laravel.com/blog/a-letter-to-the-laravel-community>
- Laravel Rust の導入（Rust 1.99 以上、Node と Git、既定は PostgreSQL、SQLite は feature の切り替え、`/up`、`laravel dev` は 8000 番）: <https://laravel.com/rust/docs/installation>
- Laravel Go の導入（Go 1.27 以上、`--go`、SQLite は `go.laravel.com/db/sqlite`）: <https://laravel.com/go/docs/installation>
- Laravel PHP 13.x の導入（php.new、`--php`、既定は SQLite）: <https://laravel.com/docs/13.x/installation>
- crates.io の `laravel-rust`（0.3.0、2026-12-08、rust_version 1.99、初版 0.1.1 は 2026-11-30）: <https://crates.io/crates/laravel-rust>
- リポジトリ laravel/rust-framework（MIT、既定のブランチ `0.x`、`Cargo.toml` と `UPGRADE.md` を v0.3.0 で読んだ）: <https://github.com/laravel/rust-framework>
- Go のモジュール `go.laravel.com`（v0.3.0、2026-12-08。v0.1.0〜v0.3.0）: <https://proxy.golang.org/go.laravel.com/@latest>
- リポジトリ laravel/go-framework（MIT、`go.mod` は `go 1.27`、`modernc.org/sqlite v1.62.0`、ビューは `html/template`）: <https://github.com/laravel/go-framework>
- Packagist: laravel/framework v13.46.0（2026-12-08、PHP `^8.3`）、laravel/laravel v13.11.0、inertiajs/inertia-laravel v3.8.0: <https://packagist.org/packages/laravel/framework>
- Laravel CLI 0.5.2（2026-12-07）とインストーラ: <https://github.com/laravel/cli-releases/releases/tag/v0.5.2>、<https://laravel.com/install.sh>
- php.new の Linux 用スクリプト（Herd Lite の静的バイナリ、sudo なし）: <https://php.new/install/linux/8.5>
- vfox-php（mise の php。ソースからビルドし apt の依存を要求）: <https://github.com/jdx/vfox-php>
- FrankenPHP v1.14.1（2026-12-03、PHP 8.5 の静的バイナリ）: <https://frankenphp.dev/docs/>
