# 第 12 章 Rails と Phoenix — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（契約・`seed.json`・契約テスト・`app.toml`）、第 1 章（ポータルのカード）、第 2 章（用語の slug と分類）、第 3 章（カードの記法と検証）、第 5 章（レンダリング方式の対応表）
- 見積もり: 節 5 個、セッション 5 回

## 1. ねらい

- 「規約が設定に勝る」（Rails）と「明示的なデータの変換」（Phoenix と Ecto）の違いを、同じ L0〜L2 のコードの差で言える。
- Active Record（オブジェクトが行を持つ）と Ecto（スキーマ・changeset・Repo を分ける）の設計の差を、入力の検証と関係の読み込みで説明できる。
- サーバ駆動の UI を 2 通りで作り、違いが分かる。Hotwire は「HTTP で HTML の断片を送る」、LiveView は「接続ごとの BEAM のプロセスが状態を持ち、WebSocket で差分を送る」。
- どちらも JS を切っても契約テスト（L0〜L2）が通る作り（プログレッシブエンハンスメント）にでき、その理由を言える。
- Rails 8 の Solid Queue・Solid Cache・Solid Cable が、Redis なしに SQLite だけでジョブ・キャッシュ・Pub/Sub を賄うことを説明できる。
- mise で Ruby・Erlang・Elixir の版を固定し、`bundle install` と `mix deps.get` を再現できる。

## 2. 範囲

- やること: Rails 8.1 と Phoenix 1.8 で用語集 Wiki の L0〜L2 を作る。それぞれ「基本の MPA」を作り、同じ経路のまま Hotwire と LiveView で作り直す。Solid Queue と Solid Cache は小さな機能で動かし、Solid Cable は設定だけを置く。
- やらないこと: L3〜L5。Turbo Streams の WebSocket 配信（`broadcasts_refreshes`）、Phoenix Channels・Presence・LiveView の他の利用者への push（第 16 章）。デプロイ（Kamal、Thruster、`mix release` の配布。第 18・19 章）。Tailwind と daisyUI（共通の `wiki.css` を使う。第 15 章）。ブラウザでの E2E（第 17 章）。

## 3. 節立て

版は 2026-12-09 に RubyGems・Hex・npm・GitHub のリリースで確認（14 節）。

| 節 | 作るもの | そのフレームワークならではの学び | 使う技術と版 |
| --- | --- | --- | --- |
| 12.1 Rails 基本 | `src/Ruby/wiki-rails/`（ポート 8121）。MPA と JSON API | 規約が設定に勝る。ジェネレータの出力を読み、Active Record の規約（`id`、`type` 列）を契約に合わせて外す所で規約の効き方を知る | Ruby 4.0.7、rails 8.1.4.1、sqlite3 gem 2.10.2（x86_64-linux-gnu の事前ビルド版）、puma 8.2.0、propshaft 1.3.2、importmap-rails 2.2.3 |
| 12.2 Rails Hotwire と Solid | 12.1 と同じアプリに Turbo Frames・Turbo Streams（HTTP）・Stimulus を足す。Solid Queue のジョブと Solid Cache | HTML over the wire。サーバが HTML の断片を返し、自作の JS は Stimulus の 1 個だけ | turbo-rails 2.0.23（@hotwired/turbo 8.0.23）、stimulus-rails 1.3.4（@hotwired/stimulus 3.2.2）、solid_queue 1.7.2、solid_cache 1.0.10、solid_cable 4.1.0 |
| 12.3 Phoenix 基本 | `src/Elixir/wiki-phoenix/`（ポート 8122、アプリ名 `wiki_phoenix`）。コントローラと HEEx の MPA、JSON API | Ecto の changeset。入力の検証を「データの変換」として書き、契約のエラーコードに 1 対 1 で写す | Erlang/OTP 27.3.4.19、Elixir 1.20.5-otp-27、phoenix 1.8.17、phx_new 1.8.17、ecto 3.15.0、ecto_sql 3.15.0、ecto_sqlite3 0.27.0、exqlite 0.44.0、bandit 1.15.0 |
| 12.4 Phoenix LiveView | 12.3 の一覧・詳細・フォームを LiveView に置き換える（同じ URL） | 接続ごとのプロセスが状態を持つ。初回は普通の HTML（dead render）、接続後は差分だけを送る | phoenix_live_view 1.2.16、phoenix_pubsub 2.4.1、esbuild 0.10.1（Hex） |
| 12.5 解説とまとめ | `content/chapters/12-rails-phoenix/`、カード、用語、小演習の解答例 | 2 つのサーバ駆動 UI と第 5 章の方式の対応 | — |

### 3.1 Rails（12.1・12.2）の作り方

- 生成: `gem install rails -v 8.1.4.1 --no-document` のあと、`src/Ruby/` で `rails _8.1.4.1_ new wiki-rails --database=sqlite3 --skip-git --skip-docker --skip-kamal --skip-thruster --skip-action-mailer --skip-action-mailbox --skip-action-text --skip-active-storage --skip-jbuilder --skip-system-test`。Hotwire・importmap・propshaft・Solid・rubocop・brakeman・`bin/ci` は残す。
- 生成の記録: `bin/rails g scaffold Term slug title reading summary body:text` の出力を一度作り、差分を README に貼ってから契約に合わせて削る（ジェネレータを読む教材にする）。
- モデル: `Term`（`self.primary_key = "slug"`、マイグレーションは `id: false` と `t.string :slug, primary_key: true`）、`Alias`・`Spec`・`Relation`。`Relation` は列 `type` が単一テーブル継承の規約に当たるので `self.inheritance_column = nil` を書く。複合主キーは `self.primary_key = [:source, :type, :target]`。`narrower` は `Term.has_many :narrower_relations, -> { where(type: "broader") }, class_name: "Relation", foreign_key: :target` で逆から引く。
- DB: `config/database.yml` の development の `database:` を `<%= ENV.fetch("WIKI_DB", "var/wiki.sqlite3") %>` にする。STRICT テーブルはマイグレーションの `options: "STRICT"` で作れるか確かめる【未確認】。無理なら通常のテーブルで済ませ、README に差を書く（契約テストは HTTP しか見ない）。
- 初期データ: rake タスク `wiki:seed_if_empty`（`WIKI_SEED` を読み、`terms` が空なら全用語 → 関係の順に入れる）。
- 契約への合わせ込み: 書き込みの成功は `redirect_to …, status: :see_other`。検証の失敗は `render :new, status: :unprocessable_content`。CSRF の失敗は既定の 422 を `rescue_from ActionController::InvalidAuthenticityToken` で 403 に直す。フォームは `form_with(…, authenticity_token: false)` にし、`hidden_field_tag :authenticity_token, form_authenticity_token, data: { csrf: true }` を自分で置く。JSON は `Api::TermsController < ActionController::API` に分け、`request.media_type != "application/json"` を 415、パースの失敗（`ActionDispatch::Http::Parameters::ParseError`）を 400 の Problem Details にする。長さは `String#length`（コードポイント）で数える。
- `/healthz` は Rails 既定の `/up` とは別に足す（`{"status":"ok","framework":"Rails","contract":"1.1.0"}`）。
- 12.2 の Hotwire: 一覧の結果を `<turbo-frame id="term-results">` で包み、検索フォームに `data-turbo-frame` を付ける。Stimulus の `search_controller.js`（入力から 300 ms 待って `requestSubmit()`）を 1 個だけ書く。削除は `format.turbo_stream` で `<li>` を消し、HTML の 303 も残す。Turbo は「成功は 303、失敗は 4xx で再描画」を要求するので、契約の 303・422 とそのまま合う。
- 12.2 の Solid: development でも `config.active_job.queue_adapter = :solid_queue` と `config.cache_store = :solid_cache_store` にし、queue と cache の DB を `var/` に置く。ジョブは `TermStatsJob`（書き込みのたびに「関係の多い用語 上位 5」を計算して `Rails.cache` に入れる）。トップページはキャッシュがあれば出す。Puma の中で動かす（`SOLID_QUEUE_IN_PUMA=1`）。Solid Cable は `config/cable.yml` の development を `solid_cable` にするだけで、使うのは第 16 章。
- 第 16 章への備え: 書き込みは `Term` のモデルの 3 か所（作成・更新・削除）を通す。`broadcasts_refreshes` を 1 行足せば配信できる位置を README に書いておく。

### 3.2 Phoenix（12.3・12.4）の作り方

- 生成: `mix archive.install hex phx_new 1.8.17 --force` のあと、`src/Elixir/` で `mix phx.new wiki-phoenix --app wiki_phoenix --module WikiPhoenix --database sqlite3 --no-mailer --no-gettext --no-dashboard --no-tailwind`。esbuild は LiveView の JS に要るので残す。生成された `AGENTS.md` は残す。
- 構成: コンテキスト `WikiPhoenix.Terms`（`list/1`・`get!/1`・`create/1`・`update/2`・`delete/1`）に書き込みを集める。スキーマ `Term` は `@primary_key {:slug, :string, autogenerate: false}`、`Relation` は `@primary_key false`。
- 検証: `Term.changeset/2` で `validate_required`・`validate_format`・`validate_length(count: :codepoints)`（既定は書記素で数えるので契約と食い違う）を使い、`changeset.errors` を契約のコード（`required`・`too_long` など）に写す関数を 1 個書く。
- DB: `config/runtime.exs` で `database: System.get_env("WIKI_DB") || Path.expand("../var/wiki.db", __DIR__)`。マイグレーションは `create table(:terms, primary_key: false, options: "STRICT")`【未確認: ecto_sqlite3 が `options` を CREATE TABLE の末尾に付けるか】。
- 監督木: `Application` の子に `{Ecto.Migrator, repos: …}` と、空なら `WIKI_SEED` を読む一度きりの `Task` を Repo の後に置く。BEAM と OTP の解説の題材にする（Repo のプロセスを `Process.exit/2` で落とし、再起動されるのを `iex -S mix` で見る）。
- 契約への合わせ込み: `redirect/2` は既定で 302 なので `conn |> put_status(:see_other) |> redirect(to: …)`。検証の失敗は `put_status(422)`。CSRF の失敗は `Plug.CSRFProtection` が 403 を返す（そのまま）。hidden の入力は `<input type="hidden" data-csrf name="_csrf_token" value={get_csrf_token()}>` を自分で置く。JSON は `:api` のパイプラインに Content-Type の検査の plug を足し、415・400 を Problem Details で返す。
- 12.4 の LiveView: `live "/terms", TermLive.Index` など GET の 4 画面を置き換える。初回の HTML は契約の要素をそのまま含む。フォームは `action` と `method="post"` を残したまま `phx-change="validate"`・`phx-submit="save"` を付け、JS が無いときは 12.3 のコントローラに POST が届く。検索は `phx-change` と `push_patch` で URL の `?q=` を更新する。CSRF の値は `live_session :wiki, session: {WikiPhoenixWeb.CSRF, :session, []}` で conn から渡す【未確認: dead render と接続後で同じ値を出せるか。駄目ならフォームの画面だけコントローラに残す】。
- 第 16 章への備え: `Terms` の書き込み 3 関数の末尾に `Phoenix.PubSub.broadcast(WikiPhoenix.PubSub, "term:" <> slug, …)` を足せば、詳細の LiveView の `handle_info/2` で受けられる。この章では topic の名前と置き場所を README に決めるだけにし、配信はしない。

## 4. 共通お題との関係

- 2 実装とも L0〜L2 を作り、第 0 章の契約テストを通す。12.2 と 12.4 は作り直しの後も同じ契約テストが通ること（JS なしで動くこと）を条件にする。L3〜L5 は作らない。
- `app.toml` の例（Rails）: `setup = "bundle install"`、`start = "bin/rails db:prepare wiki:seed_if_empty && SOLID_QUEUE_IN_PUMA=1 bin/rails server -b 127.0.0.1 -p $PORT"`。Phoenix: `setup = "mix deps.get && mix compile"`（初回のコンパイルが `run.py` の 60 秒の待ちを越えないように）、`start = "mix phx.server"`（`PORT` は生成された `config/dev.exs` が読む）。

## 5. ポータルへの載せ方

| カード | 概要（40〜60 字） | サムネイルに写すもの |
| --- | --- | --- |
| Wiki — Rails | 規約とジェネレータで骨組みを作り、Hotwire で HTML の断片を差し替える用語集 Wiki | 用語の詳細と右下のフレームワーク名 |
| Wiki — Phoenix | Ecto の changeset で検証し、LiveView が接続ごとのプロセスで差分を送る用語集 Wiki | 入力途中に検証のエラーが出たフォーム |

島は作らない（どちらもサーバが要る）。解説のページに、12.4 の LiveView の WebSocket のフレーム（ブラウザの開発者ツールの画面）と 12.2 の Turbo Frame の応答の HTML を並べた図を置く。

## 6. 用語の候補

`ruby-on-rails` Ruby on Rails、`convention-over-configuration` 設定より規約、`active-record-pattern` Active Record パターン、`active-record` Active Record（Rails）、`rails-generator` ジェネレータ、`rails-migration` Rails のマイグレーション、`single-table-inheritance` 単一テーブル継承、`strong-parameters` Strong Parameters、`authenticity-token` authenticity_token、`hotwire` Hotwire、`turbo-drive` Turbo Drive、`turbo-frames` Turbo Frames、`turbo-streams` Turbo Streams、`stimulus` Stimulus、`importmap` import maps、`propshaft` Propshaft、`solid-queue` Solid Queue、`solid-cache` Solid Cache、`solid-cable` Solid Cable、`puma` Puma、`bundler` Bundler、`elixir` Elixir、`erlang-otp` Erlang/OTP、`beam` BEAM、`supervision-tree` 監督木、`genserver` GenServer、`phoenix` Phoenix、`plug` Plug、`heex` HEEx、`ecto` Ecto、`ecto-changeset` changeset、`ecto-repo` Repo、`phoenix-context` コンテキスト、`liveview` LiveView、`dead-render` dead render、`phoenix-pubsub` Phoenix.PubSub、`phoenix-channels` Phoenix Channels、`mix` Mix、`hex` Hex（計 39 語。`liveview`・`hotwire` は第 5 章と共有）

関係の例:

- `active-record` —仕様→ `active-record-pattern`、`ecto` —代替→ `active-record`
- `turbo-frames` —上位→ `hotwire`、`hotwire` —上位→ `server-driven-ui`
- `liveview` —前提→ `phoenix-channels`、`liveview` —関連→ `hotwire`
- `supervision-tree` —前提→ `beam`、`genserver` —上位→ `erlang-otp`
- `solid-cable` —代替→ `phoenix-pubsub`

## 7. Anki のカードの例

目標 40 枚（穴埋め 28、穴埋め選択 12）。置き場は `content/cards/12-rails-phoenix/`。

```yaml
cards:
- id: Z-RP-001
  text: Rails のモデルに type という列があると、[[単一テーブル継承]]の列として扱われる。
- id: Z-RP-002
  text: Ecto の validate_length は既定で書記素を数える。コードポイントで数えるには count: [[:codepoints]] を渡す。
- id: Z-RP-003
  text: Phoenix の redirect/2 が既定で返す状態コードは [[302]] である。
```

```yaml
cards:
- id: Q-RP-001
  question: Turbo でページの一部の領域だけを差し替える要素は [[]] である。
  choices:
  - turbo-frame
  - turbo-stream
  - turbo-drive
  - turbo-cable
  answer: 1
- id: Q-RP-002
  question: Rails 8 で Redis を使わずにデータベースでジョブを動かす既定の部品は [[]] である。
  choices:
  - Sidekiq
  - Solid Queue
  - Solid Cache
  - Resque
  answer: 2
```

## 8. 小演習の案

1. Rails: `Term` に `has_many :aliases` があるとき、一覧で別名を出すとクエリが N+1 になることを `ActiveSupport::Notifications` で数え、`includes(:aliases)` で 2 回に減らす。
2. Rails: 削除の Turbo Stream を `remove` から「件数の `<p id="total">` も更新する」2 つの stream に増やし、HTML の 303 の経路も壊れていないことを契約テストで確かめる。
3. Phoenix: changeset に「`summary` に `title` と同じ文字列を禁止する」独自の検証を足し、JSON（422）と LiveView の入力途中の表示の両方に出す。
4. Phoenix: `iex -S mix phx.server` で `:observer` の代わりに `Supervisor.which_children/1` を見て、`Repo` を落としても一覧が数百 ms で戻ることを確かめる。
5. 比較: JS を切ったブラウザで両方の検索を使い、Hotwire 版と LiveView 版の通信（HTTP の回数、WebSocket のフレーム）を表にする。

## 9. 前提と環境

- 手元の版（2026-12-09 に確認）: Ruby 4.0.7（mise にあるが全域の既定は未設定。`ruby --version` は失敗する）、gem 4.0.20、bundler 4.0.20。Erlang/OTP 27.3.4.19、Elixir 1.18.3-otp-27、Mix 1.18.3。gcc 15.2.0、make、sqlite3 3.53.4。
- 要件との照合: rails 8.1.4.1 と sqlite3 2.10.2 は Ruby `>= 3.2`（sqlite3 の事前ビルド版は `< 4.1.dev`）で 4.0.7 に合う。phoenix 1.8.17・phoenix_live_view 1.2.16・ecto 3.15.0 は Elixir `~> 1.15`、phx_new 1.8.17・ecto_sqlite3 0.27.0・exqlite 0.44.0 は `~> 1.17` で、手元の 1.18.3 でも動く。ただし Elixir の修正は最新の 1.20 系だけに入り、1.18 は安全の修正だけなので 1.20.5 に上げる。1.20 は OTP 27〜29 に対応するので、手元の OTP 27 のまま `1.20.5-otp-27` を使える（Elixir は事前ビルドの取得だけで済む）。
- mise での固定: 根の `mise.toml` の `[tools]` に `ruby = "4.0.7"`、`erlang = "27.3.4.19"`、`elixir = "1.20.5-otp-27"` を足し、`mise install --locked` と `mise.lock` を更新する（12.1・12.3 の各最初のセッション）。Elixir の `-otp-NN` は erlang のメジャーと揃える（GlobeMode の `mise.toml` の注記と同じ）。
- ネイティブ拡張: sqlite3 gem は事前ビルド版が選ばれるので `libsqlite3-dev` は要らない（`Gemfile.lock` の `PLATFORMS` に `x86_64-linux` があること）。bootsnap・puma・nio4r・msgpack・date などは gcc と make だけで作れる（手元にある）。注意は psych: Ruby 同梱は 5.3.1、RubyGems の最新は 5.5.2 で、新しい方が解決されると libyaml のヘッダが要る（`libyaml-dev` は無い）。exqlite は事前ビルドの NIF を取り、無ければ gcc で sqlite を作る。
- RAM 7 GB: Rails（Puma と Solid Queue）と BEAM は各 150〜300 MB の見込み【未確認】。同時に起動するのは 1 個にし、最初の `mix compile` は単独で回す。
- **エージェントができること**: `mise install`（Elixir の取得、mise にある Ruby・Erlang の固定）、`gem install rails`、`mix archive.install`、`bundle install`、`mix deps.get`、アプリの生成・起動・検査。
- **ユーザーが行うこと**: `sudo apt install libyaml-dev`（psych の新版が解決されて失敗したとき。代わりに `gem "psych", "~> 5.3.1"` で同梱版に固定する手もある）、`sudo apt install inotify-tools`（Phoenix の自動再読み込みに使う。無くても警告だけ）、Ruby 4.0.10 や OTP 28・29 へ上げる場合の源からのビルドに要る `libssl-dev`・`libncurses-dev` など。ブラウザでの見た目の確認。クラウドは使わない。

## 10. セッション分割

| 順 | `<topic>` | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `rb-wiki-rails` | 12.1。mise に ruby を足す | 第 0 章の契約の後。3 と並行できる |
| 2 | `rb-wiki-hotwire` | 12.2 | 1 の後 |
| 3 | `ex-wiki-phoenix` | 12.3。mise に erlang・elixir を足す | 1 と並行できる（`mise.toml` の衝突は後のほうが rebase で直す） |
| 4 | `ex-wiki-liveview` | 12.4 | 3 の後。2 と並行できる |
| 5 | `rp-guide` | 12.5。解説・用語・カード・小演習の解答例、第 5 章の対応表の 2 行の更新 | 1〜4 の後 |

## 11. 完了の定義

- Rails（`src/Ruby/wiki-rails/` で）: `bundle install` の後 `bundle exec rubocop`、`bundle exec brakeman -q --no-pager`、`bin/rails test` が終了コード 0（`bin/ci` にまとめる）。`bin/rails db:migrate:status` に down が 0 件。
- 12.2: `bin/rails test` に、`Accept: text/vnd.turbo-stream.html` の削除が `<turbo-stream action="remove" target="term_<slug>">` を返す検査と、`Turbo-Frame: term-results` 付きの検索が `<turbo-frame id="term-results">` を含む検査と、`perform_enqueued_jobs` で `TermStatsJob` を回してキャッシュに上位 5 件が入る検査がある。
- Phoenix（`src/Elixir/wiki-phoenix/` で）: `mix precommit`（`compile --warnings-as-errors`、`deps.unlock --unused`、`format`、`test`）と `mix format --check-formatted` が終了コード 0。
- 12.4: `Phoenix.LiveViewTest` で、検索の `render_change` が結果を絞ることと、フォームの `render_change` が `<li data-field="slug" data-code="invalid_format">` を出すことの検査がある。
- 両方: `mise run wiki:test src/Ruby/wiki-rails` と `mise run wiki:test src/Elixir/wiki-phoenix` が L2 で通る（12.2・12.4 の後もやり直す）。`mise run wiki:thumb` でサムネイルができる。`mix.lock`・`Gemfile.lock` をコミットしている。
- 解説: ポータルのビルドが通り、リンク切れと用語の参照切れが 0 件。カード: 検証の ERROR が 0 件。

## 12. 他章との分担と依頼

| 相手 | 依頼・受け取るもの |
| --- | --- |
| 第 0 章 | ポートの割り当て（案: Rails 8121、Phoenix 8122）。`app.toml` の `setup` が `run.py test` の前に 1 回回ること（Phoenix の初回コンパイルが 60 秒を越えるため）。`data-csrf` の hidden を自前で置く前提で XPath を書くこと |
| 第 5 章 | 対応表の Rails・Phoenix の行はこの章の 12.5 で更新する。「JS なしで動くか」の比較で、Hotwire と LiveView はこの章の作りでは true になる（`worksWithoutJs`） |
| 第 6 章 | Active Record と Ecto を ORM の 2 つの型（Active Record パターンと Repository／Data Mapper 寄り）の例として使ってよい |
| 第 13 章 | 12.1 の `brakeman` の結果を事例に使ってよい。CSRF の 422→403 の直し方の点検 |
| 第 16 章 | L4 の代表に Phoenix を推す。PubSub の topic `term:<slug>` と書き込みの集約先（`WikiPhoenix.Terms`）を用意しておく。Rails は `broadcasts_refreshes` と Solid Cable の設定を渡す |
| 第 17 章 | CI のジョブに `mise install` の後 `bin/ci` と `mix precommit` を足す（初回の `deps.compile` を cache する） |
| 第 18・19 章 | Kamal 2.12.0・Thruster・`mix release` の扱いは任せる |

## 13. リスクと未決事項

- psych の新版が解決されると `bundle install` が libyaml のヘッダ不足で止まる。12.1 の最初に確かめ、止まったらユーザーの作業（`libyaml-dev`）か同梱版への固定を選ぶ。
- STRICT テーブル: Rails と ecto_sqlite3 のマイグレーションで `options: "STRICT"` が通るか【未確認】。
- LiveView のフォームでの CSRF の値の受け渡し（3.2）【未確認】。駄目ならフォームの 2 画面だけコントローラに残し、LiveView は一覧・詳細と入力途中の検証にする。
- Phoenix の dev 環境での起動は初回コンパイルに時間がかかる。`run.py` の 60 秒を越えたら `MIX_ENV=prod` の起動（`mix assets.deploy` と `PHX_SERVER=true`）に切り替える案。
- Elixir 1.21.0-rc.0（2026-11-30）と Ruby 4.1.0-preview2（2026-12-08）が出ている。章の作業中に正式版が出ると版が古くなる。
- Phoenix 1.8.17 は Channels のメッセージによる DoS と Presence の落ちる不具合の修正を含むので、これ未満にしない。

ユーザーに聞くこと:

1. Ruby は手元にある 4.0.7 で固定してよいか（最新の 4.0.10 に上げるには源からのビルドで `libyaml-dev`・`libssl-dev` などの sudo が要る見込み）。
2. Erlang は手元の OTP 27 のままでよいか（OTP 29.2 が 2026-12-09 に出た。上げるなら sudo のパッケージとビルドの時間が要る）。
3. Phoenix の 12.4 は既定の Tailwind と daisyUI を外し、共通の `wiki.css` だけにしてよいか。

## 14. 出典

確認日はすべて 2026-12-09。

- RubyGems の API（版、公開日、`ruby_version`、platform）: <https://rubygems.org/api/v1/versions/rails.json>、<https://rubygems.org/api/v1/versions/sqlite3.json>、<https://rubygems.org/api/v1/versions/psych.json>、<https://rubygems.org/api/v1/gems/solid_queue.json>、<https://rubygems.org/api/v1/gems/solid_cache.json>、<https://rubygems.org/api/v1/gems/solid_cable.json>、<https://rubygems.org/api/v1/gems/turbo-rails.json>、<https://rubygems.org/api/v1/gems/stimulus-rails.json>、<https://rubygems.org/api/v1/gems/puma.json>、<https://rubygems.org/api/v1/gems/propshaft.json>、<https://rubygems.org/api/v1/gems/importmap-rails.json>、<https://rubygems.org/api/v1/gems/kamal.json>
- Rails 8.1 のリリースノート（Active Job Continuations、Local CI の `bin/ci`、Markdown の描画、関連の非推奨化）: <https://guides.rubyonrails.org/8_1_release_notes.html>
- Hex の API（版、Elixir の要件、依存）: <https://hex.pm/api/packages/phoenix/releases/1.8.17>、<https://hex.pm/api/packages/phoenix_live_view/releases/1.2.16>、<https://hex.pm/api/packages/ecto/releases/3.15.0>、<https://hex.pm/api/packages/ecto_sqlite3/releases/0.27.0>、<https://hex.pm/api/packages/exqlite/releases/0.44.0>、<https://hex.pm/api/packages/phx_new/releases/1.8.17>、<https://hex.pm/api/packages/bandit/releases/1.15.0>、<https://hex.pm/api/packages/phoenix_pubsub>、<https://hex.pm/api/packages/esbuild>
- Phoenix 1.8 の変更履歴（1.8.0 は 2025-08-05、スコープ、`mix precommit`、AGENTS.md、1.8.8 で LiveView 1.2、1.8.17 の安全の修正）: <https://github.com/phoenixframework/phoenix/blob/v1.8/CHANGELOG.md>
- LiveView 1.2 の変更履歴（1.2.0 は 2026-06-10、Colocated CSS など）: <https://github.com/phoenixframework/phoenix_live_view/blob/v1.2/CHANGELOG.md>
- Elixir と OTP の対応表と保守の方針（1.20 は OTP 27〜29、修正は最新の minor だけ）: <https://elixir.hexdocs.pm/compatibility-and-deprecations.html>
- Elixir のリリース（1.20.5 は 2026-10-29、1.21.0-rc.0 は 2026-11-30）: <https://github.com/elixir-lang/elixir/releases>
- Erlang/OTP のリリース（OTP-29.2、OTP-27.3.4.21 は 2026-12-09）: <https://github.com/erlang/otp/releases>
- Ruby のリリース（4.0.10 は 2026-11-18、4.1.0-preview2 は 2026-12-08）: <https://github.com/ruby/ruby/releases>
- npm（@hotwired/turbo 8.0.23、@hotwired/stimulus 3.2.2）: <https://registry.npmjs.org/@hotwired/turbo>、<https://registry.npmjs.org/@hotwired/stimulus>
- 手元の確認: `mise ls`、`timeout 20 elixir --version < /dev/null`、`timeout 20 mix --version < /dev/null`、mise の Ruby 4.0.7 の `Psych::VERSION`（5.3.1）、`dpkg -s`（libyaml-dev・libssl-dev・libsqlite3-dev・inotify-tools が無い。build-essential・zlib1g-dev・libffi-dev はある）
- 手本: GlobeMode の `src/Elixir/phoenix_fmt/`（Phoenix 1.8.16、bandit、`mix precommit`）と `mise.toml`（elixir の `-otp-NN` の注記）
